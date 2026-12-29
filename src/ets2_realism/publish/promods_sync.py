"""AST-pure local ProMods Workshop ledger, DI builder protocol, and sync engine."""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import tempfile
import time
import zipfile
import zlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ets2_realism.paths import DEFAULT_BASELINE_REL, resolve_bundled_path
from ets2_realism.publish._io import is_dir_junction, read_utf8_no_bom, write_bytes_atomic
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
from ets2_realism.publish.vdf import (
    MAX_CHANGENOTE_UTF8_BYTES,
    StagingLayout,
    format_plain_text_changenote,
    prepare_steamcmd_upload,
)
from ets2_realism.registry.models import Season
from ets2_realism.registry.snapshot import (
    RealismSnapshot,
    load_realism_snapshot,
    verify_snapshot_file,
)
from ets2_realism.sii.document import SiiDocument
from ets2_realism.validate.workshop import validate_workshop_package
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError

ProModsEditionStatus = Literal[
    "uploaded",
    "skipped_unchanged",
    "dry_run_prepared",
    "failed",
    "skipped_not_targeted",
]

DEFAULT_PROMODS_STATE_PATH: Final[Path] = Path("state/promods_published.local.json")
DEFAULT_SNAPSHOTS_RELEASE_TAG: Final[str] = "snapshots-latest"
DEFAULT_GH_SNAPSHOT_TIMEOUT_SECONDS: Final[float] = 120.0

_CANONICAL_EDITIONS: Final[tuple[Season, ...]] = ("summer", "winter")
_SHA256_PATTERN: Final[str] = r"^[0-9a-f]{64}$"
_ISO_DATE_PATTERN: Final[str] = r"^\d{4}-\d{2}-\d{2}$"
_FORBIDDEN_LEDGER_FILENAMES: Final[frozenset[str]] = frozenset(
    {
        "published.json",
        "prices.lock.json",
        "changelog_summer.md",
        "changelog_winter.md",
    }
)
_MAX_HIGHLIGHT_BULLETS: Final[int] = 25

_PACK_LAYER_TO_LABEL: Final[dict[str, str]] = {
    "promods_eu_def": "EU",
    "promods_eu_assets": "EU",
    "promods_tgs_defmap": "TGS",
    "promods_tgs_assets": "TGS",
    "promods_me_defmap": "ME",
    "promods_me_assets": "ME",
    "promods_ma_defmap": "MA",
    "promods_ma_assets": "MA",
}
_CANONICAL_PACK_LABEL_ORDER: Final[tuple[str, ...]] = ("EU", "TGS", "ME", "MA")
_SAFE_FUEL_MODULE_RE: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9_]{1,64}$")

_WINDOWS_SCS_PATH_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\r\n\"'<>|;,)\]:]*\.(?:scs|zip)\b"
)
_WINDOWS_DRIVE_PATH_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\r\n\"'<>|;,)\]:]+"
)
_UNC_PATH_RE: Final[re.Pattern[str]] = re.compile(r"\\\\[^\r\n\"'<>|;,)\]:]+")
_WINDOWS_USERS_REL_RE: Final[re.Pattern[str]] = re.compile(r"(?i)\\Users\\[^\r\n\"'<>|;,)\]:]+")
_POSIX_HOME_PATH_RE: Final[re.Pattern[str]] = re.compile(r"(?:/Users/|/home/)[^\r\n\"'<>|;,)\]:]+")
_SCS_FILENAME_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(?:[^\s\"'<>|/\\,;()\[\]]+\.scs|\bpromods-[^\s\"'<>|/\\,;()\[\]]+\.zip)\b"
)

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
    "ResolvedProModsSnapshots",
    "assert_promods_state_isolated",
    "load_local_promods_ledger",
    "resolve_promods_snapshots",
    "restamp_promods_manifest_version",
    "run_local_promods_sync",
    "serialize_local_promods_ledger_bytes",
    "synthesize_promods_changenote",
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
    countries_patched: int = Field(ge=1)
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
    receipts_dir: Path | None = None
    mod_dir: Path | None = None
    snapshots_dir: Path | None = None
    bundle_snapshots_dir: Path | None = None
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


class ResolvedProModsSnapshots(BaseModel):
    """Fail-closed 3-tier resolved and SHA256SUMS-verified ProMods snapshots (D-10, D-11)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    source: Literal["explicit_dir", "bundle", "gh_release"]
    snapshots_dir: Path
    checksums_path: Path
    snapshot_paths: dict[Season, Path]
    snapshot_sha256s: dict[Season, str]
    snapshots: dict[Season, RealismSnapshot]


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


def _scrub_sensitive_text(
    text: str,
    *,
    steam_username: str | None = None,
    local_paths: Sequence[Path | None] = (),
) -> str:
    """Scrub local filesystem paths, ProMods archive names, and Steam username."""
    cleaned = text
    literal_candidates: set[str] = set()
    for raw_path in local_paths:
        if raw_path is None:
            continue
        for variant in (str(raw_path), raw_path.as_posix()):
            if len(variant) >= 2:
                literal_candidates.add(variant)
        with contextlib.suppress(OSError):
            resolved = raw_path.resolve()
            for variant in (str(resolved), resolved.as_posix()):
                if len(variant) >= 2:
                    literal_candidates.add(variant)
    for literal in sorted(literal_candidates, key=len, reverse=True):
        cleaned = re.compile(re.escape(literal), re.IGNORECASE).sub("[REDACTED_PATH]", cleaned)

    cleaned = _WINDOWS_SCS_PATH_RE.sub("[REDACTED_PATH]", cleaned)
    cleaned = _WINDOWS_DRIVE_PATH_RE.sub("[REDACTED_PATH]", cleaned)
    cleaned = _UNC_PATH_RE.sub("[REDACTED_PATH]", cleaned)
    cleaned = _WINDOWS_USERS_REL_RE.sub("[REDACTED_PATH]", cleaned)
    cleaned = _POSIX_HOME_PATH_RE.sub("[REDACTED_PATH]", cleaned)
    cleaned = _SCS_FILENAME_RE.sub("[REDACTED_ARCHIVE]", cleaned)
    if steam_username is not None:
        clean_user = steam_username.strip()
        if len(clean_user) >= 3:
            cleaned = re.compile(re.escape(clean_user), re.IGNORECASE).sub(
                "[REDACTED_USER]",
                cleaned,
            )
    return cleaned


def resolve_promods_snapshots(
    *,
    targeted_editions: Sequence[Season],
    allow_gh_fallback: bool,
    explicit_snapshots_dir: Path | None = None,
    bundle_snapshots_dir: Path | None = None,
    download_dir: Path | None = None,
    gh_executable: str = "gh",
    runner: SubprocessRunner | SubprocessRunnerWithCwd = subprocess.run,
    cwd: Path | None = None,
    timeout: float = DEFAULT_GH_SNAPSHOT_TIMEOUT_SECONDS,
) -> ResolvedProModsSnapshots:
    """Resolve and fail-closed verify ProMods snapshots across 3 strict tiers (D-10, D-11)."""
    ordered_editions: list[Season] = []
    for ed in targeted_editions:
        if ed not in ordered_editions:
            ordered_editions.append(ed)
    if not ordered_editions:
        raise ValueError("At least one targeted edition is required to resolve ProMods snapshots")

    source: Literal["explicit_dir", "bundle", "gh_release"]
    active_dir: Path
    if explicit_snapshots_dir is not None:
        source = "explicit_dir"
        active_dir = explicit_snapshots_dir
    elif bundle_snapshots_dir is not None:
        source = "bundle"
        active_dir = bundle_snapshots_dir
    else:
        if not allow_gh_fallback:
            raise ValueError(
                "No ProMods snapshots directory available: Phase A bundle is missing "
                "dist/snapshots/ and --snapshots-dir was not provided (gh release download "
                "snapshots-latest fallback is disabled to enforce strict Core-ProMods parity)"
            )
        if download_dir is None:
            raise ValueError(
                "download_dir is required for standalone gh release download snapshots-latest"
            )
        if download_dir.is_symlink() or is_dir_junction(download_dir):
            raise ValueError(
                f"Snapshot download directory must not be a symlink or junction: {download_dir}"
            )
        if download_dir.parent.is_symlink() or is_dir_junction(download_dir.parent):
            raise ValueError(
                "Snapshot download parent directory must not be a symlink or junction: "
                f"{download_dir.parent}"
            )
        download_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            gh_executable,
            "release",
            "download",
            DEFAULT_SNAPSHOTS_RELEASE_TAG,
            "--pattern",
            "realism-snapshot-*.json",
            "--pattern",
            "SHA256SUMS.txt",
            "--dir",
            str(download_dir),
            "--clobber",
        ]
        try:
            proc = _invoke_command(runner, cmd, timeout=timeout, cwd=cwd)
        except FileNotFoundError as exc:
            raise ValueError(
                f"GitHub CLI {gh_executable!r} not found while downloading "
                f"{DEFAULT_SNAPSHOTS_RELEASE_TAG}"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise ValueError(
                f"Timed out downloading {DEFAULT_SNAPSHOTS_RELEASE_TAG} snapshots via gh"
            ) from exc
        except OSError as exc:
            raise ValueError(
                f"Failed executing gh release download {DEFAULT_SNAPSHOTS_RELEASE_TAG}: "
                f"{_scrub_sensitive_text(str(exc), local_paths=(download_dir,))}"
            ) from exc
        if proc.returncode != 0:
            err_detail = _scrub_sensitive_text(
                (proc.stderr or proc.stdout or "").strip(),
                local_paths=(download_dir,),
            )
            raise ValueError(
                f"gh release download {DEFAULT_SNAPSHOTS_RELEASE_TAG} exited with code "
                f"{proc.returncode}: {err_detail or 'no output'}"
            )
        source = "gh_release"
        active_dir = download_dir

    if active_dir.is_symlink() or is_dir_junction(active_dir):
        raise ValueError(f"Snapshots directory must not be a symlink or junction: {active_dir}")
    if not active_dir.is_dir():
        raise ValueError(f"Snapshots directory does not exist: {active_dir}")

    resolved_dir = active_dir.resolve()
    checksums_path = active_dir / "SHA256SUMS.txt"
    if checksums_path.is_symlink() or is_dir_junction(checksums_path):
        raise ValueError(f"SHA256SUMS.txt must not be a symlink or junction: {checksums_path}")
    if not checksums_path.is_file():
        raise ValueError(f"Missing required SHA256SUMS.txt in snapshots directory ({source})")
    resolved_checksums = checksums_path.resolve()
    if not resolved_checksums.is_relative_to(resolved_dir):
        raise ValueError("SHA256SUMS.txt resolves outside snapshots directory")

    snapshot_paths: dict[Season, Path] = {}
    snapshot_sha256s: dict[Season, str] = {}
    snapshots: dict[Season, RealismSnapshot] = {}

    for edition in ordered_editions:
        snap_path = active_dir / f"realism-snapshot-{edition}.json"
        if snap_path.is_symlink() or is_dir_junction(snap_path):
            raise ValueError(f"Snapshot file must not be a symlink or junction: {snap_path}")
        if not snap_path.is_file():
            raise ValueError(
                f"Missing required snapshot file realism-snapshot-{edition}.json ({source})"
            )
        resolved_snap = snap_path.resolve()
        if not resolved_snap.is_relative_to(resolved_dir):
            raise ValueError(
                f"Snapshot file realism-snapshot-{edition}.json resolves outside snapshots dir"
            )

        verification = verify_snapshot_file(
            snap_path,
            checksums_path=checksums_path,
            expected_edition=edition,
        )
        if not verification.ok or not verification.checksum_verified or verification.sha256 is None:
            detail = _scrub_sensitive_text(
                "; ".join(verification.issues) or "checksum verification failed",
                local_paths=(
                    active_dir,
                    explicit_snapshots_dir,
                    bundle_snapshots_dir,
                    download_dir,
                ),
            )
            raise ValueError(f"Snapshot verification failed for {edition}: {detail}")

        snapshot = load_realism_snapshot(snap_path)
        snapshot_paths[edition] = resolved_snap
        snapshot_sha256s[edition] = verification.sha256
        snapshots[edition] = snapshot

    return ResolvedProModsSnapshots(
        source=source,
        snapshots_dir=resolved_dir,
        checksums_path=resolved_checksums,
        snapshot_paths=snapshot_paths,
        snapshot_sha256s=snapshot_sha256s,
        snapshots=snapshots,
    )


def _canonical_pack_labels(packs_discovered: Sequence[str]) -> list[str]:
    present = {
        label
        for raw_pack in packs_discovered
        if (label := _PACK_LAYER_TO_LABEL.get(raw_pack.strip().lower())) is not None
    }
    return [label for label in _CANONICAL_PACK_LABEL_ORDER if label in present]


def _sanitize_fuel_modules(pm_fuel_modules_emitted: Sequence[str]) -> list[str]:
    result: list[str] = []
    for raw_mod in pm_fuel_modules_emitted:
        token = raw_mod.strip()
        if _SAFE_FUEL_MODULE_RE.fullmatch(token) and token not in result:
            result.append(token)
    return result


def _extract_changelog_highlights(
    bundle_changelog_markdown: str | None,
    *,
    edition: Season,
) -> list[str]:
    if not bundle_changelog_markdown or not bundle_changelog_markdown.strip():
        return []
    season_title = "Summer" if edition == "summer" else "Winter"
    normalized = bundle_changelog_markdown.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    for target_heading in (
        "## Changes Since Previous Snapshot",
        f"## {season_title} Edition Highlights",
    ):
        bullets: list[str] = []
        in_section = False
        for raw_line in lines:
            stripped = raw_line.strip()
            if stripped == target_heading:
                in_section = True
                continue
            if not in_section:
                continue
            if stripped.startswith("## "):
                break
            if stripped.startswith("- "):
                bullets.append(stripped)
                if len(bullets) >= _MAX_HIGHLIGHT_BULLETS:
                    break
        if bullets:
            return bullets
    return []


def synthesize_promods_changenote(
    *,
    edition: Season,
    package_version: str,
    build_date: str,
    packs_discovered: Sequence[str],
    countries_patched: int,
    vanilla_countries_emitted: int,
    promods_countries_emitted: int,
    pm_fuel_modules_emitted: Sequence[str],
    snapshot_sha256: str,
    bundle_changelog_markdown: str | None = None,
    steam_username: str | None = None,
    max_bytes: int = MAX_CHANGENOTE_UTF8_BYTES,
) -> tuple[str, bool]:
    """Synthesize a leak-free plain-text ProMods Workshop changenote capped at 8,000 UTF-8 B."""
    season_title = "Summer" if edition == "summer" else "Winter"
    pack_labels = _canonical_pack_labels(packs_discovered)
    packs_text = ", ".join(pack_labels) if pack_labels else "none"
    fuel_modules = _sanitize_fuel_modules(pm_fuel_modules_emitted)
    modules_text = ", ".join(fuel_modules) if fuel_modules else "none"
    short_sha = snapshot_sha256.strip()[:12]

    lines: list[str] = [
        f"ETS2 Country Realism - ProMods {season_title} Edition {package_version} ({build_date})",
        f"Packs: {packs_text}",
        (
            f"Countries Patched: {countries_patched} "
            f"({vanilla_countries_emitted} Vanilla+DLC + {promods_countries_emitted} ProMods)"
        ),
        f"ProMods Fuel Modules: {modules_text}",
        f"Snapshot SHA-256: {short_sha}",
    ]

    highlights = _extract_changelog_highlights(bundle_changelog_markdown, edition=edition)
    if highlights:
        lines.append("")
        lines.append("Weekly Highlights:")
        lines.extend(highlights)

    raw_text = _scrub_sensitive_text("\n".join(lines), steam_username=steam_username)
    return format_plain_text_changenote(raw_text, max_bytes=max_bytes)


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
    normalized_name = promods_state_path.name.lower()
    if normalized_name in _FORBIDDEN_LEDGER_FILENAMES:
        raise ValueError(
            f"Refusing to use tracked Core filename {normalized_name!r} for local "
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


def _validate_restamp_package_version(package_version: str) -> str:
    if not package_version or not package_version.strip():
        raise ValueError("package_version must not be empty or whitespace-only")
    for ch in package_version:
        code = ord(ch)
        if ch in {'"', "\\"} or code < 0x20 or code == 0x7F:
            raise ValueError(
                f"Disallowed character U+{code:04X} in package_version for manifest.sii restamp"
            )
    return package_version


def restamp_promods_manifest_version(
    workshop_dir: Path,
    package_version: str,
    *,
    expected_canonical_sha256: str,
    baseline_dir: Path,
) -> None:
    """Surgically restamp ``universal/manifest.sii`` ``package_version`` via ``SiiDocument``."""
    clean_version = _validate_restamp_package_version(package_version)
    if workshop_dir.is_symlink() or is_dir_junction(workshop_dir):
        raise ValueError(f"Workshop directory must not be a symlink or junction: {workshop_dir}")
    if not workshop_dir.is_dir():
        raise ValueError(f"Workshop directory does not exist: {workshop_dir}")

    resolved_workshop = workshop_dir.resolve()
    universal_dir = workshop_dir / "universal"
    if universal_dir.is_symlink() or is_dir_junction(universal_dir):
        raise ValueError(
            f"Workshop universal/ directory must not be a symlink or junction: {universal_dir}"
        )

    manifest_path = universal_dir / "manifest.sii"
    if manifest_path.is_symlink() or is_dir_junction(manifest_path):
        raise ValueError(
            f"universal/manifest.sii must not be a symlink or junction: {manifest_path}"
        )
    if not manifest_path.is_file():
        raise ValueError(f"Missing universal/manifest.sii under Workshop directory: {workshop_dir}")
    if not manifest_path.resolve().is_relative_to(resolved_workshop):
        raise ValueError("universal/manifest.sii resolves outside Workshop directory")

    original_bytes = manifest_path.read_bytes()
    doc = SiiDocument.parse(original_bytes, require_siinunit=True)
    mod_unit = doc.get_unit(class_name="mod_package")
    if mod_unit is None:
        raise ValueError("Missing mod_package unit in universal/manifest.sii")
    version_attr = mod_unit.get_scalar("package_version")
    if version_attr is None:
        raise ValueError("Missing package_version attribute in universal/manifest.sii")
    doc.update_attribute_value(version_attr, f'"{clean_version}"')
    write_bytes_atomic(manifest_path, doc.to_bytes())

    try:
        actual_sha256 = compute_workshop_canonical_sha256(workshop_dir)
        if actual_sha256 != expected_canonical_sha256:
            raise ValueError(
                "Surgical manifest.sii restamp violated canonical SHA-256 invariance: "
                f"expected {expected_canonical_sha256}, got {actual_sha256}"
            )

        report = validate_workshop_package(
            workshop_dir,
            baseline_dir=baseline_dir,
            profile="promods",
        )
        if not report.ok or report.error_count > 0 or report.warning_count > 0 or report.issues:
            issue_summary = "; ".join(
                f"[{issue.severity.upper()} {issue.code}] {issue.path or '<root>'}: {issue.detail}"
                for issue in report.issues[:5]
            )
            raise ValueError(
                f"Restamped ProMods package failed profile='promods' validation: "
                f"{issue_summary or 'unknown validation error'}"
            )
    except Exception:
        with contextlib.suppress(OSError):
            write_bytes_atomic(manifest_path, original_bytes)
        raise


def _read_optional_bundle_changelog(
    changelogs_dir: Path | None,
    edition: Season,
) -> str | None:
    if changelogs_dir is None:
        return None
    if changelogs_dir.is_symlink() or is_dir_junction(changelogs_dir):
        raise ValueError(
            f"Changelogs directory must not be a symlink or junction: {changelogs_dir}"
        )
    if not changelogs_dir.is_dir():
        return None
    candidate = changelogs_dir / f"CHANGELOG_{edition.upper()}.md"
    if candidate.is_symlink() or is_dir_junction(candidate):
        raise ValueError(f"Bundle changelog file must not be a symlink or junction: {candidate}")
    if not candidate.is_file():
        return None
    if not candidate.resolve().is_relative_to(changelogs_dir.resolve()):
        raise ValueError("Bundle changelog file resolves outside changelogs directory")
    return read_utf8_no_bom(candidate, label="Bundle changelog")


def _validate_optional_item_id(value: int | None, *, edition: Season) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or value <= 0:
        raise ValueError(
            f"Invalid Workshop publishedfileid for ProMods {edition}: must be a positive integer"
        )
    return value


def _build_preflight_failure_result(
    *,
    target_set: set[Season],
    item_ids: Mapping[Season, int | None],
    existing_ledger: LocalProModsLedger,
    error_summary: str,
) -> tuple[dict[Season, LocalSyncProModsEditionOutcome], LocalProModsFinalizationResult]:
    outcomes: dict[Season, LocalSyncProModsEditionOutcome] = {}
    retained_editions: list[Season] = []
    failed_editions: list[Season] = []
    for edition in _CANONICAL_EDITIONS:
        if edition not in target_set:
            outcomes[edition] = LocalSyncProModsEditionOutcome(
                edition=edition,
                status="skipped_not_targeted",
            )
            if edition in existing_ledger.editions:
                retained_editions.append(edition)
            continue
        raw_id = item_ids.get(edition)
        safe_id = (
            raw_id if (raw_id is not None and not isinstance(raw_id, bool) and raw_id > 0) else None
        )
        outcomes[edition] = LocalSyncProModsEditionOutcome(
            edition=edition,
            status="failed",
            publishedfileid=safe_id,
            error_summary=error_summary,
        )
        failed_editions.append(edition)
        retained_editions.append(edition)
    finalization = LocalProModsFinalizationResult(
        ledger=existing_ledger,
        ledger_changed=False,
        wrote_ledger=False,
        advanced_editions=[],
        retained_editions=retained_editions,
        failed_editions=failed_editions,
    )
    return outcomes, finalization


@dataclass(frozen=True, slots=True)
class _ResolvedSyncOptions:
    ephemeral_root: Path | None
    targeted: tuple[Season, ...]
    item_ids: dict[Season, int | None]
    allow_gh_fallback: bool
    snapshots_dir: Path | None
    bundle_snapshots_dir: Path | None
    bundle_changelogs_dir: Path | None
    build_date_str: str | None
    mod_dir: Path | None
    promods_state_path: Path
    core_state_path: Path
    receipts_dir: Path | None
    baseline_dir: Path | None
    steamcmd_executable: Path | None
    steam_username: str | None
    layout: StagingLayout
    require_all_packs: bool
    force: bool
    dry_run: bool
    smoke_probe: bool
    strict_smoke_probe: bool
    gh_executable: str


@dataclass(frozen=True, slots=True)
class _SingleEditionSyncResult:
    outcome: LocalSyncProModsEditionOutcome
    new_state: LocalProModsEditionState | None = None
    advanced: bool = False
    retained: bool = False
    failed: bool = False


def _resolve_sync_options(
    config: ProModsSyncConfig | None,
    *,
    ephemeral_root: Path | None,
    targeted_editions: Sequence[Season] | None,
    item_ids: Mapping[Season, int | None] | None,
    allow_gh_snapshot_fallback: bool | None,
    snapshots_dir: Path | None,
    bundle_snapshots_dir: Path | None,
    bundle_changelogs_dir: Path | None,
    release_summary_build_date: str | None,
    mod_dir: Path | None,
    promods_state_path: Path | None,
    core_state_path: Path | None,
    receipts_dir: Path | None,
    baseline_dir: Path | None,
    steamcmd_executable: Path | None,
    steam_username: str | None,
    layout: StagingLayout | None,
    require_all_packs: bool | None,
    force: bool | None,
    dry_run: bool | None,
    smoke_probe: bool | None,
    strict_smoke_probe: bool | None,
    gh_executable: str | None,
) -> _ResolvedSyncOptions:
    return _ResolvedSyncOptions(
        ephemeral_root=(
            ephemeral_root
            if ephemeral_root is not None
            else (config.ephemeral_root if config is not None else None)
        ),
        targeted=(
            tuple(targeted_editions)
            if targeted_editions is not None
            else (config.target_editions if config is not None else _CANONICAL_EDITIONS)
        ),
        item_ids=(
            dict(item_ids)
            if item_ids is not None
            else (dict(config.item_ids) if config is not None else {})
        ),
        allow_gh_fallback=(
            allow_gh_snapshot_fallback
            if allow_gh_snapshot_fallback is not None
            else (config.allow_gh_snapshots_fallback if config is not None else False)
        ),
        snapshots_dir=(
            snapshots_dir
            if snapshots_dir is not None
            else (config.snapshots_dir if config is not None else None)
        ),
        bundle_snapshots_dir=(
            bundle_snapshots_dir
            if bundle_snapshots_dir is not None
            else (config.bundle_snapshots_dir if config is not None else None)
        ),
        bundle_changelogs_dir=(
            bundle_changelogs_dir
            if bundle_changelogs_dir is not None
            else (config.changelogs_dir if config is not None else None)
        ),
        build_date_str=(
            release_summary_build_date
            if release_summary_build_date is not None
            else (
                config.build_date.isoformat()
                if config is not None and config.build_date is not None
                else None
            )
        ),
        mod_dir=(
            mod_dir if mod_dir is not None else (config.mod_dir if config is not None else None)
        ),
        promods_state_path=(
            promods_state_path
            if promods_state_path is not None
            else (config.promods_state_path if config is not None else DEFAULT_PROMODS_STATE_PATH)
        ),
        core_state_path=(
            core_state_path
            if core_state_path is not None
            else (config.core_state_path if config is not None else Path("state/published.json"))
        ),
        receipts_dir=(
            receipts_dir
            if receipts_dir is not None
            else (config.receipts_dir if config is not None else None)
        ),
        baseline_dir=(
            baseline_dir
            if baseline_dir is not None
            else (config.baseline_dir if config is not None else None)
        ),
        steamcmd_executable=(
            steamcmd_executable
            if steamcmd_executable is not None
            else (config.steamcmd_executable if config is not None else None)
        ),
        steam_username=(
            steam_username
            if steam_username is not None
            else (config.steam_username if config is not None else None)
        ),
        layout=(layout if layout is not None else (config.layout if config is not None else "dir")),
        require_all_packs=(
            require_all_packs
            if require_all_packs is not None
            else (config.require_all_packs if config is not None else True)
        ),
        force=(force if force is not None else (config.force if config is not None else False)),
        dry_run=(
            dry_run if dry_run is not None else (config.dry_run if config is not None else False)
        ),
        smoke_probe=(
            smoke_probe
            if smoke_probe is not None
            else (config.smoke_probe if config is not None else False)
        ),
        strict_smoke_probe=(
            strict_smoke_probe
            if strict_smoke_probe is not None
            else (config.strict_smoke_probe if config is not None else False)
        ),
        gh_executable=(
            gh_executable
            if gh_executable is not None
            else (config.gh_executable if config is not None else "gh")
        ),
    )


def _sync_single_promods_edition(
    edition: Season,
    *,
    opts: _ResolvedSyncOptions,
    prev_state: LocalProModsEditionState | None,
    resolved_snapshots: ResolvedProModsSnapshots,
    effective_build_date: date,
    resolved_baseline_dir: Path,
    run_root: Path,
    scrub_local_paths: Sequence[Path | None],
    promods_builder: ProModsBuildCallback,
    smoke_probe_transport: SteamWebApiPostTransport | None,
    runner: SubprocessRunner | SubprocessRunnerWithCwd,
    clock: Callable[[], float],
    sleeper: Callable[[float], None],
) -> _SingleEditionSyncResult:
    raw_item_id = opts.item_ids.get(edition)
    valid_item_id: int | None = None
    canonical_sha256: str | None = None
    final_version: str | None = None
    snapshot_sha256 = resolved_snapshots.snapshot_sha256s[edition]
    snap_path = resolved_snapshots.snapshot_paths[edition]
    snapshot = resolved_snapshots.snapshots[edition]
    packs_discovered: list[str] = []
    countries_patched: int | None = None
    pm_fuel_modules: list[str] = []
    receipt: SteamCmdPublishReceipt | None = None
    advanced_state: LocalProModsEditionState | None = None
    did_advance = False

    try:
        valid_item_id = _validate_optional_item_id(raw_item_id, edition=edition)
        if not opts.dry_run and valid_item_id is None:
            raise ValueError(f"Missing or invalid Workshop publishedfileid for ProMods {edition}")

        game_prefix = _derive_game_version_prefix(snapshot.baseline_game_version)
        iso_year, iso_week, _ = effective_build_date.isocalendar()
        default_week_version = f"{game_prefix}-{iso_year}.{iso_week:02d}"
        initial_version = (
            prev_state.package_version if prev_state is not None else default_week_version
        )

        build_out = promods_builder(
            edition,
            out_dir=run_root / "promods-build" / edition,
            mod_dir=opts.mod_dir,
            snapshot_path=snap_path,
            checksums_path=resolved_snapshots.checksums_path,
            require_all_packs=opts.require_all_packs,
            baseline_dir=resolved_baseline_dir,
            package_version=initial_version,
        )
        packs_discovered = list(build_out.packs_discovered)
        countries_patched = build_out.countries_patched
        pm_fuel_modules = list(build_out.pm_fuel_modules_emitted)

        canonical_sha256 = compute_workshop_canonical_sha256(build_out.workshop_dir)
        final_version, changed = resolve_next_package_version(
            prev_state,
            canonical_sha256,
            effective_build_date,
            game_version_prefix=game_prefix,
        )

        if not opts.force and not changed:
            return _SingleEditionSyncResult(
                outcome=LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="skipped_unchanged",
                    publishedfileid=valid_item_id,
                    payload_sha256=canonical_sha256,
                    package_version=final_version,
                    snapshot_sha256=snapshot_sha256,
                    packs_discovered=packs_discovered,
                    countries_patched=countries_patched,
                    pm_fuel_modules_emitted=pm_fuel_modules,
                ),
                retained=True,
            )

        if final_version != build_out.package_version:
            restamp_promods_manifest_version(
                build_out.workshop_dir,
                final_version,
                expected_canonical_sha256=canonical_sha256,
                baseline_dir=resolved_baseline_dir,
            )

        bundle_changelog_md = _read_optional_bundle_changelog(
            opts.bundle_changelogs_dir,
            edition,
        )
        changenote_text, _ = synthesize_promods_changenote(
            edition=edition,
            package_version=final_version,
            build_date=effective_build_date.isoformat(),
            packs_discovered=packs_discovered,
            countries_patched=build_out.countries_patched,
            vanilla_countries_emitted=build_out.vanilla_countries_emitted,
            promods_countries_emitted=build_out.promods_countries_emitted,
            pm_fuel_modules_emitted=pm_fuel_modules,
            snapshot_sha256=snapshot_sha256,
            bundle_changelog_markdown=bundle_changelog_md,
            steam_username=opts.steam_username,
        )

        if opts.dry_run:
            if valid_item_id is not None:
                prepare_steamcmd_upload(
                    edition=edition,
                    publishedfileid=valid_item_id,
                    source_workshop_dir=build_out.workshop_dir,
                    staging_dir=run_root / "staged" / f"promods_{edition}",
                    vdf_path=run_root / "vdf" / f"promods_{edition}.vdf",
                    changenote_markdown=changenote_text,
                    layout=opts.layout,
                    baseline_dir=resolved_baseline_dir,
                    profile="promods",
                )
            else:
                val_report = validate_workshop_package(
                    build_out.workshop_dir,
                    baseline_dir=resolved_baseline_dir,
                    profile="promods",
                )
                if (
                    not val_report.ok
                    or val_report.error_count > 0
                    or val_report.warning_count > 0
                    or val_report.issues
                ):
                    issue_summary = "; ".join(
                        f"[{i.severity.upper()} {i.code}] {i.path or '<root>'}: {i.detail}"
                        for i in val_report.issues[:5]
                    )
                    raise ValueError(
                        "ProMods dry-run profile='promods' validation failed: "
                        f"{issue_summary or 'unknown validation error'}"
                    )
            return _SingleEditionSyncResult(
                outcome=LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="dry_run_prepared",
                    publishedfileid=valid_item_id,
                    payload_sha256=canonical_sha256,
                    package_version=final_version,
                    snapshot_sha256=snapshot_sha256,
                    packs_discovered=packs_discovered,
                    countries_patched=countries_patched,
                    pm_fuel_modules_emitted=pm_fuel_modules,
                ),
                retained=True,
            )

        assert valid_item_id is not None
        if opts.steamcmd_executable is None:
            raise ValueError("steamcmd_executable is required for live ProMods uploads")
        if not opts.steam_username or not opts.steam_username.strip():
            raise ValueError("steam_username is required for live ProMods uploads")

        candidate_state = LocalProModsEditionState(
            anchor_date=snapshot.anchor_date,
            baseline_game_version=snapshot.baseline_game_version,
            country_count=build_out.countries_patched,
            vanilla_country_count=build_out.vanilla_countries_emitted,
            promods_country_count=build_out.promods_countries_emitted,
            file_count=build_out.workshop_file_count,
            package_version=final_version,
            payload_sha256=canonical_sha256,
            snapshot_sha256=snapshot_sha256,
            packs_discovered=packs_discovered,
            pm_fuel_modules_emitted=pm_fuel_modules,
        )

        prepared = prepare_steamcmd_upload(
            edition=edition,
            publishedfileid=valid_item_id,
            source_workshop_dir=build_out.workshop_dir,
            staging_dir=run_root / "staged" / f"promods_{edition}",
            vdf_path=run_root / "vdf" / f"promods_{edition}.vdf",
            changenote_markdown=changenote_text,
            layout=opts.layout,
            baseline_dir=resolved_baseline_dir,
            profile="promods",
        )
        resolved_steamcmd = resolve_steamcmd_executable(opts.steamcmd_executable)
        receipt = run_steamcmd_publish(
            steamcmd_executable=resolved_steamcmd,
            vdf_path=prepared.vdf_path,
            edition=edition,
            publishedfileid=valid_item_id,
            auth_mode="cached_login",
            credentials=SteamCmdCredentials(username=opts.steam_username.strip()),
            layout=opts.layout,
            temp_root=run_root / "steamcmd-temp",
            working_dir=resolved_steamcmd.parent,
            payload_sha256=canonical_sha256,
            package_version=final_version,
            runner=runner,
            clock=clock,
            sleeper=sleeper,
            smoke_probe=opts.smoke_probe,
            strict_smoke_probe=opts.strict_smoke_probe,
            smoke_probe_transport=smoke_probe_transport,
        )

        if receipt.ok and (prev_state is None or prev_state != candidate_state):
            advanced_state = candidate_state
            did_advance = True

        if opts.receipts_dir is not None:
            write_publish_receipt(
                receipt,
                opts.receipts_dir / f"promods-{edition}-receipt.json",
            )

        if receipt.ok:
            return _SingleEditionSyncResult(
                outcome=LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="uploaded",
                    publishedfileid=valid_item_id,
                    payload_sha256=canonical_sha256,
                    package_version=final_version,
                    snapshot_sha256=snapshot_sha256,
                    packs_discovered=packs_discovered,
                    countries_patched=countries_patched,
                    pm_fuel_modules_emitted=pm_fuel_modules,
                    receipt=receipt,
                ),
                new_state=advanced_state,
                advanced=did_advance,
                retained=not did_advance,
            )

        sanitized_err = _scrub_sensitive_text(
            receipt.error_summary or "SteamCMD ProMods upload failed",
            steam_username=opts.steam_username,
            local_paths=scrub_local_paths,
        )
        return _SingleEditionSyncResult(
            outcome=LocalSyncProModsEditionOutcome(
                edition=edition,
                status="failed",
                publishedfileid=valid_item_id,
                payload_sha256=canonical_sha256,
                package_version=final_version,
                snapshot_sha256=snapshot_sha256,
                packs_discovered=packs_discovered,
                countries_patched=countries_patched,
                pm_fuel_modules_emitted=pm_fuel_modules,
                receipt=receipt,
                error_summary=sanitized_err,
            ),
            retained=True,
            failed=True,
        )
    except (
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
        zlib.error,
        zipfile.BadZipFile,
    ) as exc:
        return _SingleEditionSyncResult(
            outcome=LocalSyncProModsEditionOutcome(
                edition=edition,
                status="failed",
                publishedfileid=valid_item_id,
                payload_sha256=canonical_sha256,
                package_version=final_version,
                snapshot_sha256=snapshot_sha256,
                packs_discovered=packs_discovered,
                countries_patched=countries_patched,
                pm_fuel_modules_emitted=pm_fuel_modules,
                receipt=receipt,
                error_summary=_scrub_sensitive_text(
                    str(exc),
                    steam_username=opts.steam_username,
                    local_paths=scrub_local_paths,
                ),
            ),
            new_state=advanced_state,
            advanced=did_advance,
            retained=not did_advance,
            failed=True,
        )


def run_local_promods_sync(
    config: ProModsSyncConfig | None = None,
    *,
    ephemeral_root: Path | None = None,
    targeted_editions: Sequence[Season] | None = None,
    promods_builder: ProModsBuildCallback,
    item_ids: Mapping[Season, int | None] | None = None,
    allow_gh_snapshot_fallback: bool | None = None,
    snapshots_dir: Path | None = None,
    bundle_snapshots_dir: Path | None = None,
    bundle_changelogs_dir: Path | None = None,
    release_summary_build_date: str | None = None,
    mod_dir: Path | None = None,
    promods_state_path: Path | None = None,
    core_state_path: Path | None = None,
    receipts_dir: Path | None = None,
    baseline_dir: Path | None = None,
    steamcmd_executable: Path | None = None,
    steam_username: str | None = None,
    layout: StagingLayout | None = None,
    require_all_packs: bool | None = None,
    force: bool | None = None,
    dry_run: bool | None = None,
    smoke_probe: bool | None = None,
    strict_smoke_probe: bool | None = None,
    smoke_probe_transport: SteamWebApiPostTransport | None = None,
    gh_executable: str | None = None,
    repo_root: Path | None = None,
    runner: SubprocessRunner | SubprocessRunnerWithCwd = subprocess.run,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> tuple[dict[Season, LocalSyncProModsEditionOutcome], LocalProModsFinalizationResult]:
    """Execute 3-tier snapshots, single-build restamp, profile='promods' staging & sync."""
    opts = _resolve_sync_options(
        config,
        ephemeral_root=ephemeral_root,
        targeted_editions=targeted_editions,
        item_ids=item_ids,
        allow_gh_snapshot_fallback=allow_gh_snapshot_fallback,
        snapshots_dir=snapshots_dir,
        bundle_snapshots_dir=bundle_snapshots_dir,
        bundle_changelogs_dir=bundle_changelogs_dir,
        release_summary_build_date=release_summary_build_date,
        mod_dir=mod_dir,
        promods_state_path=promods_state_path,
        core_state_path=core_state_path,
        receipts_dir=receipts_dir,
        baseline_dir=baseline_dir,
        steamcmd_executable=steamcmd_executable,
        steam_username=steam_username,
        layout=layout,
        require_all_packs=require_all_packs,
        force=force,
        dry_run=dry_run,
        smoke_probe=smoke_probe,
        strict_smoke_probe=strict_smoke_probe,
        gh_executable=gh_executable,
    )

    if opts.strict_smoke_probe and not opts.smoke_probe:
        raise ValueError("strict_smoke_probe=True requires smoke_probe=True")
    assert_promods_state_isolated(
        opts.promods_state_path,
        core_state_path=opts.core_state_path,
    )

    ordered_targets: tuple[Season, ...] = tuple(
        ed for ed in _CANONICAL_EDITIONS if ed in set(opts.targeted)
    )
    target_set = set(ordered_targets)

    # Pre-flight ledger load & build date parsing (isolated into structured failed outcomes)
    preflight_local_paths: tuple[Path | None, ...] = (
        opts.mod_dir,
        opts.snapshots_dir,
        opts.bundle_snapshots_dir,
        opts.promods_state_path,
    )
    existing_ledger = LocalProModsLedger()
    try:
        existing_ledger = load_local_promods_ledger(
            opts.promods_state_path,
            missing_ok=True,
            core_state_path=opts.core_state_path,
        )
        effective_build_date = (
            date.fromisoformat(opts.build_date_str)
            if opts.build_date_str is not None
            else datetime.fromtimestamp(clock(), tz=UTC).date()
        )
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        return _build_preflight_failure_result(
            target_set=target_set,
            item_ids=opts.item_ids,
            existing_ledger=existing_ledger,
            error_summary=_scrub_sensitive_text(
                str(exc),
                steam_username=opts.steam_username,
                local_paths=preflight_local_paths,
            ),
        )

    if not ordered_targets:
        outcomes_empty: dict[Season, LocalSyncProModsEditionOutcome] = {
            ed: LocalSyncProModsEditionOutcome(edition=ed, status="skipped_not_targeted")
            for ed in _CANONICAL_EDITIONS
        }
        retained_empty: list[Season] = [
            ed for ed in _CANONICAL_EDITIONS if ed in existing_ledger.editions
        ]
        return (
            outcomes_empty,
            LocalProModsFinalizationResult(
                ledger=existing_ledger,
                ledger_changed=False,
                wrote_ledger=False,
                advanced_editions=[],
                retained_editions=retained_empty,
                failed_editions=[],
            ),
        )

    resolved_baseline_dir = resolve_bundled_path(
        DEFAULT_BASELINE_REL,
        explicit=opts.baseline_dir,
    )
    outcomes: dict[Season, LocalSyncProModsEditionOutcome] = {}
    new_editions: dict[Season, LocalProModsEditionState] = dict(existing_ledger.editions)
    advanced_editions: list[Season] = []
    retained_editions: list[Season] = []
    failed_editions: list[Season] = []

    with contextlib.ExitStack() as stack:
        if opts.ephemeral_root is not None:
            opts.ephemeral_root.mkdir(parents=True, exist_ok=True)
            run_root = Path(
                stack.enter_context(
                    tempfile.TemporaryDirectory(
                        prefix="promods-run-",
                        dir=opts.ephemeral_root,
                    )
                )
            )
        else:
            run_root = Path(
                stack.enter_context(tempfile.TemporaryDirectory(prefix="ets2r-promods-sync-"))
            )

        gh_download_dir = Path(
            stack.enter_context(tempfile.TemporaryDirectory(prefix="gh-snapshots-", dir=run_root))
        )
        scrub_local_paths: tuple[Path | None, ...] = (
            *preflight_local_paths,
            run_root,
        )

        try:
            resolved_snapshots = resolve_promods_snapshots(
                targeted_editions=ordered_targets,
                allow_gh_fallback=opts.allow_gh_fallback,
                explicit_snapshots_dir=opts.snapshots_dir,
                bundle_snapshots_dir=opts.bundle_snapshots_dir,
                download_dir=gh_download_dir,
                gh_executable=opts.gh_executable,
                runner=runner,
                cwd=repo_root,
            )
        except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
            return _build_preflight_failure_result(
                target_set=target_set,
                item_ids=opts.item_ids,
                existing_ledger=existing_ledger,
                error_summary=_scrub_sensitive_text(
                    str(exc),
                    steam_username=opts.steam_username,
                    local_paths=scrub_local_paths,
                ),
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

            result = _sync_single_promods_edition(
                edition,
                opts=opts,
                prev_state=prev_state,
                resolved_snapshots=resolved_snapshots,
                effective_build_date=effective_build_date,
                resolved_baseline_dir=resolved_baseline_dir,
                run_root=run_root,
                scrub_local_paths=scrub_local_paths,
                promods_builder=promods_builder,
                smoke_probe_transport=smoke_probe_transport,
                runner=runner,
                clock=clock,
                sleeper=sleeper,
            )
            outcomes[edition] = result.outcome
            if result.new_state is not None:
                new_editions[edition] = result.new_state
            if result.advanced:
                advanced_editions.append(edition)
            if result.retained:
                retained_editions.append(edition)
            if result.failed:
                failed_editions.append(edition)

    new_ledger = LocalProModsLedger(editions=new_editions)
    ledger_changed = new_ledger != existing_ledger
    wrote_ledger = False
    if not opts.dry_run and ledger_changed:
        try:
            write_local_promods_ledger(
                new_ledger,
                opts.promods_state_path,
                core_state_path=opts.core_state_path,
            )
            wrote_ledger = True
        except (OSError, ValueError) as exc:
            ledger_err = _scrub_sensitive_text(
                f"Failed to write local ProMods ledger: {exc}",
                steam_username=opts.steam_username,
                local_paths=preflight_local_paths,
            )
            affected_editions = list(advanced_editions) or [
                ed
                for ed in _CANONICAL_EDITIONS
                if ed in outcomes and outcomes[ed].status != "skipped_not_targeted"
            ]
            for edition in affected_editions:
                if edition not in failed_editions:
                    failed_editions.append(edition)
                prev_outcome = outcomes.get(edition)
                if prev_outcome is not None:
                    combined_err = (
                        f"{prev_outcome.error_summary}; {ledger_err}"
                        if prev_outcome.error_summary
                        else ledger_err
                    )
                    outcomes[edition] = prev_outcome.model_copy(
                        update={"status": "failed", "error_summary": combined_err}
                    )
            new_ledger = existing_ledger
            ledger_changed = False
            advanced_editions = []
            retained_editions = [
                ed
                for ed in _CANONICAL_EDITIONS
                if ed in existing_ledger.editions or ed in failed_editions
            ]

    finalization = LocalProModsFinalizationResult(
        ledger=new_ledger,
        ledger_changed=ledger_changed,
        wrote_ledger=wrote_ledger,
        advanced_editions=advanced_editions,
        retained_editions=retained_editions,
        failed_editions=failed_editions,
    )
    return outcomes, finalization
