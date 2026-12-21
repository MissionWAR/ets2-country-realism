"""Canonical Workshop payload SHA-256 hashing, ISO-week versioning, and release ledger."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import tempfile
from collections.abc import Collection, Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
from ets2_realism.registry.models import Season
from ets2_realism.sii.document import SiiDocument
from ets2_realism.vfs.types import normalize_vfs_path

CANONICAL_VERSION_SENTINEL: Final[str] = "__CANONICAL__"
_CANONICAL_EDITION_ORDER: Final[tuple[Season, ...]] = ("summer", "winter")
_MANIFEST_REL_PATH: Final[str] = "universal/manifest.sii"
_SHA256_PATTERN: Final[str] = r"^[0-9a-f]{64}$"
_ISO_DATE_PATTERN: Final[str] = r"^\d{4}-\d{2}-\d{2}$"

__all__ = [
    "CANONICAL_VERSION_SENTINEL",
    "LedgerFinalizationResult",
    "PublishedEditionState",
    "PublishedLedger",
    "compute_workshop_canonical_sha256",
    "finalize_published_ledger",
    "load_published_ledger",
    "resolve_next_package_version",
    "serialize_finalization_result_bytes",
    "serialize_ledger_bytes",
    "write_published_ledger",
]


class PublishedEditionState(BaseModel):
    """Per-edition canonical release state stored inside ``state/published.json``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    anchor_date: str = Field(pattern=_ISO_DATE_PATTERN)
    baseline_game_version: str = Field(min_length=1)
    country_count: int = Field(ge=1)
    file_count: int = Field(ge=1)
    package_version: str = Field(min_length=1)
    payload_sha256: str = Field(pattern=_SHA256_PATTERN)
    snapshot_sha256: str = Field(pattern=_SHA256_PATTERN)


class PublishedLedger(BaseModel):
    """Locked D-11 ``schema_version: 1`` release ledger tracking editions independently."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    editions: dict[Season, PublishedEditionState] = Field(default_factory=dict)


class LedgerFinalizationResult(BaseModel):
    """Structured outcome of selective per-edition ``state/published.json`` finalization."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    ledger: PublishedLedger
    ledger_changed: bool
    wrote_ledger: bool
    advanced_editions: list[Season] = Field(default_factory=list)
    snapshot_only_advanced_editions: list[Season] = Field(default_factory=list)
    retained_editions: list[Season] = Field(default_factory=list)
    failed_editions: list[Season] = Field(default_factory=list)
    promoted_changelogs: list[Path] = Field(default_factory=list)


def _normalize_manifest_bytes(raw: bytes) -> bytes:
    """Replace ``package_version`` with ``__CANONICAL__`` via span-preserving SiiDocument."""
    doc = SiiDocument.parse(raw, require_siinunit=True)
    mod_unit = doc.get_unit(class_name="mod_package")
    if mod_unit is None:
        raise ValueError("Missing mod_package unit in universal/manifest.sii")
    version_attr = mod_unit.get_scalar("package_version")
    if version_attr is None:
        raise ValueError("Missing package_version attribute in universal/manifest.sii")
    doc.update_attribute_value(version_attr, f'"{CANONICAL_VERSION_SENTINEL}"')
    return doc.to_bytes()


def _is_dir_junction(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False


def compute_workshop_canonical_sha256(workshop_dir: Path) -> str:
    """Compute a length-prefixed SHA-256 over sorted POSIX files, ignoring ``package_version``."""
    if workshop_dir.is_symlink() or _is_dir_junction(workshop_dir):
        raise ValueError(f"Symlinks or junctions are not allowed as Workshop root: {workshop_dir}")
    if not workshop_dir.is_dir():
        raise FileNotFoundError(f"Workshop directory does not exist: {workshop_dir}")

    resolved_root = workshop_dir.resolve()
    entries: list[tuple[str, Path]] = []
    for dirpath_str, dirnames, filenames in os.walk(workshop_dir, followlinks=False):
        cur_dir = Path(dirpath_str)
        for dname in list(dirnames):
            dpath = cur_dir / dname
            if dpath.is_symlink() or _is_dir_junction(dpath):
                raise ValueError(
                    f"Symlinks or directory junctions are not allowed in Workshop payload: {dpath}"
                )
            if not dpath.resolve().is_relative_to(resolved_root):
                raise ValueError(f"Workshop directory escapes root directory: {dpath}")
        dirnames.sort()

        for fname in sorted(filenames):
            candidate = cur_dir / fname
            if candidate.is_symlink() or _is_dir_junction(candidate):
                raise ValueError(
                    f"Symlinks or junctions are not allowed in Workshop payload: {candidate}"
                )
            if not candidate.is_file():
                continue
            resolved_candidate = candidate.resolve()
            if not resolved_candidate.is_relative_to(resolved_root):
                raise ValueError(f"Workshop entry escapes root directory: {candidate}")
            rel_posix = candidate.relative_to(workshop_dir).as_posix()
            clean_rel = normalize_vfs_path(rel_posix)
            entries.append((clean_rel, candidate))

    entries.sort(key=lambda item: item[0])
    if not any(rel_path == _MANIFEST_REL_PATH for rel_path, _ in entries):
        raise ValueError(f"Missing {_MANIFEST_REL_PATH!r} under Workshop directory: {workshop_dir}")

    hasher = hashlib.sha256()
    for rel_path, file_path in entries:
        raw = file_path.read_bytes()
        payload = _normalize_manifest_bytes(raw) if rel_path == _MANIFEST_REL_PATH else raw
        hasher.update(rel_path.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(str(len(payload)).encode("ascii"))
        hasher.update(b"\x00")
        hasher.update(payload)
        hasher.update(b"\x00")
    return hasher.hexdigest()


def resolve_next_package_version(
    previous: PublishedEditionState | None,
    canonical_sha256: str,
    build_date: date,
    *,
    game_version_prefix: str = "1.62",
) -> tuple[str, bool]:
    """Resolve the next ISO-week ``package_version`` and whether canonical content changed."""
    if previous is not None and previous.payload_sha256 == canonical_sha256:
        return previous.package_version, False

    iso_year, iso_week, _ = build_date.isocalendar()
    base_version = f"{game_version_prefix}-{iso_year}.{iso_week:02d}"

    if previous is None:
        return base_version, True

    if previous.package_version == base_version:
        return f"{base_version}.2", True

    same_week_prefix = f"{base_version}."
    if previous.package_version.startswith(same_week_prefix):
        suffix = previous.package_version[len(same_week_prefix) :]
        if suffix.isascii() and suffix.isdigit() and int(suffix) >= 2:
            return f"{base_version}.{int(suffix) + 1}", True
        return f"{base_version}.2", True

    return base_version, True


def serialize_ledger_bytes(ledger: PublishedLedger) -> bytes:
    """Serialize ``PublishedLedger`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = ledger.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def load_published_ledger(path: Path) -> PublishedLedger:
    """Load and strictly validate a ``state/published.json`` v1 release ledger."""
    if not path.is_file():
        raise FileNotFoundError(f"Published ledger does not exist: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"Published ledger must not contain a UTF-8 BOM: {path}")
    if b"\r" in raw:
        raise ValueError(f"Published ledger must use LF line endings only: {path}")
    return PublishedLedger.model_validate_json(raw.decode("utf-8"))


def _write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            with contextlib.suppress(OSError):
                tmp_path.unlink()
        raise


def write_published_ledger(ledger: PublishedLedger, path: Path) -> bytes:
    """Write ``PublishedLedger`` deterministically and atomically to ``path``."""
    raw = serialize_ledger_bytes(ledger)
    _write_bytes_atomic(path, raw)
    return raw


def serialize_finalization_result_bytes(result: LedgerFinalizationResult) -> bytes:
    """Serialize ``LedgerFinalizationResult`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = result.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def finalize_published_ledger(
    existing_ledger: PublishedLedger,
    candidate_states: Mapping[Season, PublishedEditionState | None],
    receipts: Sequence[SteamCmdPublishReceipt],
    *,
    changed_editions: Collection[Season] = (),
    snapshot_changed_editions: Collection[Season] = (),
    state_path: Path | None = None,
    write_state: bool = False,
    changelogs_in_dir: Path | None = None,
    changelogs_out_dir: Path | None = None,
    promote_candidates_without_receipts: bool = False,
) -> LedgerFinalizationResult:
    """Selectively advance ``state/published.json`` for confirmed receipts or Phase A handoff."""
    if write_state and state_path is None:
        raise ValueError("state_path is required when write_state=True")
    if (changelogs_in_dir is None) != (changelogs_out_dir is None):
        raise ValueError(
            "changelogs_in_dir and changelogs_out_dir must both be provided or both be None"
        )
    if promote_candidates_without_receipts and receipts:
        raise ValueError(
            "promote_candidates_without_receipts=True cannot be combined with SteamCMD receipts"
        )

    changed_set = set(changed_editions)
    snapshot_changed_set = set(snapshot_changed_editions)

    receipt_by_edition: dict[Season, SteamCmdPublishReceipt] = {}
    for receipt in receipts:
        if receipt.edition in receipt_by_edition:
            raise ValueError(f"Duplicate publish receipt for edition {receipt.edition!r}")
        receipt_by_edition[receipt.edition] = receipt

    for edition in _CANONICAL_EDITION_ORDER:
        receipt = receipt_by_edition.get(edition)
        candidate = candidate_states.get(edition)
        requires_candidate = (
            (receipt is not None and receipt.ok)
            or edition in changed_set
            or edition in snapshot_changed_set
        )
        if requires_candidate and candidate is None:
            raise ValueError(f"Missing candidate_state for edition {edition!r}")
        if receipt is not None and receipt.ok:
            assert candidate is not None
            if (
                receipt.payload_sha256 is not None
                and receipt.payload_sha256 != candidate.payload_sha256
            ):
                raise ValueError(
                    f"Receipt payload_sha256 mismatch for edition {edition!r}: "
                    f"receipt={receipt.payload_sha256!r} != candidate={candidate.payload_sha256!r}"
                )
            if (
                receipt.package_version is not None
                and receipt.package_version != candidate.package_version
            ):
                raise ValueError(
                    f"Receipt package_version mismatch for edition {edition!r}: "
                    f"receipt={receipt.package_version!r} != "
                    f"candidate={candidate.package_version!r}"
                )

    new_editions: dict[Season, PublishedEditionState] = {}
    advanced_editions: list[Season] = []
    snapshot_only_advanced_editions: list[Season] = []
    retained_editions: list[Season] = []
    failed_editions: list[Season] = []

    for edition in _CANONICAL_EDITION_ORDER:
        existing_state = existing_ledger.editions.get(edition)
        candidate = candidate_states.get(edition)
        receipt = receipt_by_edition.get(edition)

        if receipt is not None and receipt.ok:
            assert candidate is not None
            if existing_state is not None and existing_state == candidate:
                new_editions[edition] = existing_state
                retained_editions.append(edition)
            else:
                new_editions[edition] = candidate
                advanced_editions.append(edition)
        elif receipt is not None:
            failed_editions.append(edition)
            retained_editions.append(edition)
            if existing_state is not None:
                new_editions[edition] = existing_state
        elif promote_candidates_without_receipts and edition in changed_set:
            assert candidate is not None
            if existing_state is not None and existing_state == candidate:
                new_editions[edition] = existing_state
                retained_editions.append(edition)
            else:
                new_editions[edition] = candidate
                advanced_editions.append(edition)
        elif (
            edition not in changed_set
            and edition in snapshot_changed_set
            and existing_state is not None
        ):
            assert candidate is not None
            if existing_state.snapshot_sha256 != candidate.snapshot_sha256:
                new_editions[edition] = existing_state.model_copy(
                    update={"snapshot_sha256": candidate.snapshot_sha256}
                )
                snapshot_only_advanced_editions.append(edition)
            else:
                new_editions[edition] = existing_state
                retained_editions.append(edition)
        else:
            if existing_state is not None:
                new_editions[edition] = existing_state
            if (
                existing_state is not None
                or edition in changed_set
                or edition in snapshot_changed_set
                or candidate is not None
            ):
                retained_editions.append(edition)

    changelogs_to_promote: list[tuple[Path, bytes]] = []
    if changelogs_in_dir is not None and changelogs_out_dir is not None and advanced_editions:
        resolved_in_dir = changelogs_in_dir.resolve()
        for edition in advanced_editions:
            filename = f"CHANGELOG_{edition.upper()}.md"
            src_path = changelogs_in_dir / filename
            if src_path.is_symlink() or _is_dir_junction(src_path):
                raise ValueError(f"Symlinked source changelog is not allowed: {src_path}")
            if not src_path.is_file():
                raise FileNotFoundError(
                    f"Source changelog does not exist for edition {edition!r}: {src_path}"
                )
            if not src_path.resolve().is_relative_to(resolved_in_dir):
                raise ValueError(f"Source changelog escapes input directory: {src_path}")
            changelogs_to_promote.append((changelogs_out_dir / filename, src_path.read_bytes()))

    new_ledger = PublishedLedger(editions=new_editions)
    ledger_changed = new_ledger != existing_ledger
    wrote_ledger = False
    if write_state and ledger_changed and state_path is not None:
        write_published_ledger(new_ledger, state_path)
        wrote_ledger = True

    promoted_changelogs: list[Path] = []
    for dst_path, raw_bytes in changelogs_to_promote:
        _write_bytes_atomic(dst_path, raw_bytes)
        promoted_changelogs.append(dst_path)

    return LedgerFinalizationResult(
        ledger=new_ledger,
        ledger_changed=ledger_changed,
        wrote_ledger=wrote_ledger,
        advanced_editions=advanced_editions,
        snapshot_only_advanced_editions=snapshot_only_advanced_editions,
        retained_editions=retained_editions,
        failed_editions=failed_editions,
        promoted_changelogs=promoted_changelogs,
    )
