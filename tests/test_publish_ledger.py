"""Unit tests for canonical SHA-256 hashing, ISO-week versioning, and PublishedLedger."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.package.builder import build_core_edition
from ets2_realism.publish.ledger import (
    CANONICAL_VERSION_SENTINEL,
    PublishedEditionState,
    PublishedLedger,
    compute_workshop_canonical_sha256,
    finalize_published_ledger,
    load_published_ledger,
    resolve_next_package_version,
    serialize_ledger_bytes,
    write_published_ledger,
)
from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
from ets2_realism.registry.models import Season
from tests._fixtures import (
    BASELINE_DIR,
    ICONS_DIR,
    LAWS_DIR,
    MAPPINGS_PATH,
    SESSION_PACKAGE_VERSION,
    clone_workshop,
)


def _sample_edition_state(
    *,
    package_version: str = "1.62-2026.47",
    payload_sha256: str | None = None,
    snapshot_sha256: str | None = None,
    anchor_date: str = "2026-07-15",
) -> PublishedEditionState:
    return PublishedEditionState(
        anchor_date=anchor_date,
        baseline_game_version="1.62.3.3",
        country_count=36,
        file_count=76,
        package_version=package_version,
        payload_sha256=payload_sha256 or hashlib.sha256(b"payload").hexdigest(),
        snapshot_sha256=snapshot_sha256 or hashlib.sha256(b"snapshot").hexdigest(),
    )


def test_canonical_sha256_ignores_manifest_package_version_only(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    built_a = session_core_editions["summer"]
    out_b = tmp_path / "week48"

    built_b = build_core_edition(
        "summer",
        out_b,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        package_version="1.62-2026.48",
    )

    manifest_a = (built_a.workshop_dir / "universal" / "manifest.sii").read_text("utf-8")
    manifest_b = (built_b.workshop_dir / "universal" / "manifest.sii").read_text("utf-8")
    assert f'"{SESSION_PACKAGE_VERSION}"' in manifest_a
    assert '"1.62-2026.48"' in manifest_b
    assert manifest_a != manifest_b
    assert CANONICAL_VERSION_SENTINEL == "__CANONICAL__"

    hash_a = compute_workshop_canonical_sha256(built_a.workshop_dir)
    hash_b = compute_workshop_canonical_sha256(built_b.workshop_dir)
    assert len(hash_a) == 64
    assert hash_a == hash_b


@pytest.mark.parametrize(
    "rel_path",
    [
        "universal/def/country/germany.sui",
        "universal/def/country/germany/speed_limits.sii",
        "universal/description.txt",
        "versions.sii",
        "universal/mod_icon.jpg",
    ],
)
def test_canonical_sha256_detects_single_byte_mutation(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    rel_path: str,
) -> None:
    workshop_dir = clone_workshop(
        session_core_editions["winter"].workshop_dir,
        tmp_path / "winter_mut",
    )
    baseline_hash = compute_workshop_canonical_sha256(workshop_dir)

    target = workshop_dir / rel_path
    original = target.read_bytes()
    mutated = original + (b" " if rel_path.endswith((".sui", ".sii", ".txt")) else b"\x00")
    target.write_bytes(mutated)

    mutated_hash = compute_workshop_canonical_sha256(workshop_dir)
    assert mutated_hash != baseline_hash


def test_resolve_next_package_version_lifecycle() -> None:
    hash_v1 = hashlib.sha256(b"v1").hexdigest()
    hash_v2 = hashlib.sha256(b"v2").hexdigest()
    hash_v3 = hashlib.sha256(b"v3").hexdigest()
    hash_v4 = hashlib.sha256(b"v4").hexdigest()

    # 2026-11-20 is ISO week 2026-W47
    friday_w47 = date(2026, 11, 20)
    friday_w48 = date(2026, 11, 27)

    # First build
    version, changed = resolve_next_package_version(None, hash_v1, friday_w47)
    assert (version, changed) == ("1.62-2026.47", True)

    state_v1 = _sample_edition_state(package_version=version, payload_sha256=hash_v1)

    # Unchanged hash on a later ISO week -> clean no-op
    version_noop, changed_noop = resolve_next_package_version(state_v1, hash_v1, friday_w48)
    assert (version_noop, changed_noop) == ("1.62-2026.47", False)

    # Same-week change -> .2 suffix
    version_hotfix2, changed_hotfix2 = resolve_next_package_version(state_v1, hash_v2, friday_w47)
    assert (version_hotfix2, changed_hotfix2) == ("1.62-2026.47.2", True)

    state_v2 = _sample_edition_state(package_version=version_hotfix2, payload_sha256=hash_v2)

    # Third same-week change -> .3 suffix
    version_hotfix3, changed_hotfix3 = resolve_next_package_version(state_v2, hash_v3, friday_w47)
    assert (version_hotfix3, changed_hotfix3) == ("1.62-2026.47.3", True)

    state_v3 = _sample_edition_state(package_version=version_hotfix3, payload_sha256=hash_v3)

    # Next-week change -> resets to 1.62-2026.48
    version_next, changed_next = resolve_next_package_version(state_v3, hash_v4, friday_w48)
    assert (version_next, changed_next) == ("1.62-2026.48", True)

    # Non-ASCII Unicode digit suffix (e.g. superscript '²') falls back safely to .2
    state_unicode = _sample_edition_state(
        package_version="1.62-2026.47.\u00b2",
        payload_sha256=hash_v1,
    )
    version_u, changed_u = resolve_next_package_version(state_unicode, hash_v2, friday_w47)
    assert (version_u, changed_u) == ("1.62-2026.47.2", True)


def test_canonical_sha256_rejects_directory_junction(
    session_core_editions: dict[str, BuiltEditionPaths],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workshop_dir = session_core_editions["summer"].workshop_dir
    target_dir = (workshop_dir / "universal").resolve()

    def _fake_is_junction(self: Path) -> bool:
        return self.resolve() == target_dir

    monkeypatch.setattr(Path, "is_junction", _fake_is_junction, raising=False)
    with pytest.raises(ValueError, match="junction"):
        compute_workshop_canonical_sha256(workshop_dir)


def test_published_ledger_round_trip_and_strict_validation(tmp_path: Path) -> None:
    summer_state = _sample_edition_state(
        package_version="1.62-2026.47",
        payload_sha256=hashlib.sha256(b"summer-payload").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snapshot").hexdigest(),
        anchor_date="2026-07-15",
    )
    winter_state = _sample_edition_state(
        package_version="1.62-2026.48",
        payload_sha256=hashlib.sha256(b"winter-payload").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snapshot").hexdigest(),
        anchor_date="2026-01-15",
    )
    ledger = PublishedLedger(editions={"summer": summer_state, "winter": winter_state})

    out_path = tmp_path / "state" / "published.json"
    written = write_published_ledger(ledger, out_path)
    assert written == serialize_ledger_bytes(ledger)
    assert not written.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in written
    assert written.endswith(b"\n")

    parsed_text = written.decode("utf-8")
    assert parsed_text == json.dumps(json.loads(parsed_text), indent=2, sort_keys=True) + "\n"

    loaded = load_published_ledger(out_path)
    assert loaded == ledger
    assert loaded.editions["summer"].package_version == "1.62-2026.47"
    assert loaded.editions["winter"].package_version == "1.62-2026.48"

    # Strict schema rejects unknown fields and malformed SHA-256 digests
    with pytest.raises(ValidationError):
        PublishedLedger.model_validate_json('{"editions": {}, "schema_version": 1, "extra": true}')

    with pytest.raises(ValidationError):
        PublishedEditionState(
            anchor_date="2026-07-15",
            baseline_game_version="1.62.3.3",
            country_count=36,
            file_count=76,
            package_version="1.62-2026.47",
            payload_sha256="NOT-A-VALID-HEX-HASH",
            snapshot_sha256=hashlib.sha256(b"snap").hexdigest(),
        )


def _sample_receipt(
    *,
    edition: Season = "summer",
    ok: bool = True,
    payload_sha256: str | None = None,
    package_version: str | None = "1.62-2026.51",
    publishedfileid: int = 3400000001,
) -> SteamCmdPublishReceipt:
    if ok:
        return SteamCmdPublishReceipt(
            edition=edition,
            auth_mode="totp",
            layout="dir",
            publishedfileid=publishedfileid,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            payload_sha256=payload_sha256,
            package_version=package_version,
        )
    return SteamCmdPublishReceipt(
        edition=edition,
        auth_mode="totp",
        layout="dir",
        publishedfileid=publishedfileid,
        ok=False,
        exit_code=5,
        bootstrap_exit_code=0,
        success_confirmed=False,
        publishedfileid_confirmed=False,
        vdf_publishedfileid_matched=True,
        auth_failure_reason="access_denied",
        error_summary="Access Denied during Workshop upload",
        payload_sha256=payload_sha256,
        package_version=package_version,
    )


def test_tracer_finalize_ledger_phase_a_handoff_promotes_editions_and_changelogs(
    tmp_path: Path,
) -> None:
    prior_summer = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"summer-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-old").hexdigest(),
        anchor_date="2026-07-15",
    )
    prior_winter = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"winter-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snap-old").hexdigest(),
        anchor_date="2026-01-15",
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_summer, "winter": prior_winter})

    cand_summer = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"summer-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-new").hexdigest(),
        anchor_date="2026-07-15",
    )
    cand_winter = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"winter-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snap-new").hexdigest(),
        anchor_date="2026-01-15",
    )

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(existing_ledger, state_path)

    changelogs_in = tmp_path / "dist" / "changelogs"
    changelogs_out = tmp_path / "repo"
    changelogs_in.mkdir(parents=True)
    changelogs_out.mkdir(parents=True)
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# Summer 1.62-2026.51\n")
    (changelogs_in / "CHANGELOG_WINTER.md").write_bytes(b"# Winter 1.62-2026.51\n")

    result = finalize_published_ledger(
        existing_ledger,
        {"summer": cand_summer, "winter": cand_winter},
        (),
        changed_editions=("summer", "winter"),
        state_path=state_path,
        write_state=True,
        changelogs_in_dir=changelogs_in,
        changelogs_out_dir=changelogs_out,
        promote_candidates_without_receipts=True,
    )

    assert result.advanced_editions == ["summer", "winter"]
    assert result.snapshot_only_advanced_editions == []
    assert result.retained_editions == []
    assert result.failed_editions == []
    assert result.ledger_changed is True
    assert result.wrote_ledger is True
    assert result.ledger.schema_version == 1
    assert result.ledger.editions["summer"] == cand_summer
    assert result.ledger.editions["winter"] == cand_winter
    assert result.promoted_changelogs == [
        changelogs_out / "CHANGELOG_SUMMER.md",
        changelogs_out / "CHANGELOG_WINTER.md",
    ]

    reloaded = load_published_ledger(state_path)
    assert reloaded == result.ledger
    assert reloaded.schema_version == 1
    assert (changelogs_out / "CHANGELOG_SUMMER.md").read_bytes() == b"# Summer 1.62-2026.51\n"
    assert (changelogs_out / "CHANGELOG_WINTER.md").read_bytes() == b"# Winter 1.62-2026.51\n"


def test_finalize_ledger_phase_a_handoff_rejects_non_empty_receipts_without_mutating_files(
    tmp_path: Path,
) -> None:
    prior_summer = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"summer-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-old").hexdigest(),
    )
    cand_summer = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"summer-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-new").hexdigest(),
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_summer})

    state_path = tmp_path / "state" / "published.json"
    original_ledger_bytes = write_published_ledger(existing_ledger, state_path)

    changelogs_in = tmp_path / "dist" / "changelogs"
    changelogs_out = tmp_path / "repo"
    changelogs_in.mkdir(parents=True)
    changelogs_out.mkdir(parents=True)
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# New Summer\n")
    (changelogs_out / "CHANGELOG_SUMMER.md").write_bytes(b"# Old Summer\n")

    receipt = _sample_receipt(
        edition="summer",
        ok=False,
        payload_sha256=cand_summer.payload_sha256,
        package_version=cand_summer.package_version,
    )

    with pytest.raises(ValueError, match="promote_candidates_without_receipts"):
        finalize_published_ledger(
            existing_ledger,
            {"summer": cand_summer, "winter": None},
            [receipt],
            changed_editions=("summer",),
            state_path=state_path,
            write_state=True,
            changelogs_in_dir=changelogs_in,
            changelogs_out_dir=changelogs_out,
            promote_candidates_without_receipts=True,
        )

    assert state_path.read_bytes() == original_ledger_bytes
    assert (changelogs_out / "CHANGELOG_SUMMER.md").read_bytes() == b"# Old Summer\n"


def test_finalize_ledger_phase_a_handoff_mixed_changed_and_snapshot_only_editions(
    tmp_path: Path,
) -> None:
    prior_summer = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"summer-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-old").hexdigest(),
        anchor_date="2026-07-15",
    )
    prior_winter = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"winter-same").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snap-old").hexdigest(),
        anchor_date="2026-01-15",
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_summer, "winter": prior_winter})

    cand_summer = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"summer-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-new").hexdigest(),
        anchor_date="2026-07-15",
    )
    winter_snap_new = hashlib.sha256(b"winter-snap-new").hexdigest()
    cand_winter = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=prior_winter.payload_sha256,
        snapshot_sha256=winter_snap_new,
        anchor_date="2026-01-15",
    )

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(existing_ledger, state_path)

    changelogs_in = tmp_path / "dist" / "changelogs"
    changelogs_out = tmp_path / "repo"
    changelogs_in.mkdir(parents=True)
    changelogs_out.mkdir(parents=True)
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# Summer 1.62-2026.51\n")
    (changelogs_in / "CHANGELOG_WINTER.md").write_bytes(b"# Winter should not copy\n")
    (changelogs_out / "CHANGELOG_WINTER.md").write_bytes(b"# Winter untouched\n")

    result = finalize_published_ledger(
        existing_ledger,
        {"summer": cand_summer, "winter": cand_winter},
        (),
        changed_editions=("summer",),
        snapshot_changed_editions=("winter",),
        state_path=state_path,
        write_state=True,
        changelogs_in_dir=changelogs_in,
        changelogs_out_dir=changelogs_out,
        promote_candidates_without_receipts=True,
    )

    assert result.advanced_editions == ["summer"]
    assert result.snapshot_only_advanced_editions == ["winter"]
    assert result.retained_editions == []
    assert result.failed_editions == []
    assert result.ledger_changed is True
    assert result.wrote_ledger is True
    assert result.ledger.editions["summer"] == cand_summer
    assert result.ledger.editions["winter"].payload_sha256 == prior_winter.payload_sha256
    assert result.ledger.editions["winter"].package_version == prior_winter.package_version
    assert result.ledger.editions["winter"].snapshot_sha256 == winter_snap_new
    assert result.promoted_changelogs == [changelogs_out / "CHANGELOG_SUMMER.md"]
    assert (changelogs_out / "CHANGELOG_SUMMER.md").read_bytes() == b"# Summer 1.62-2026.51\n"
    assert (changelogs_out / "CHANGELOG_WINTER.md").read_bytes() == b"# Winter untouched\n"


def test_finalize_ledger_phase_a_handoff_retains_identical_candidate_and_rejects_symlink_changelog(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    same_summer = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"summer-same").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-same").hexdigest(),
    )
    existing_ledger = PublishedLedger(editions={"summer": same_summer})

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(existing_ledger, state_path)

    changelogs_in = tmp_path / "dist" / "changelogs"
    changelogs_out = tmp_path / "repo"
    changelogs_in.mkdir(parents=True)
    changelogs_out.mkdir(parents=True)
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# Summer identical\n")

    noop = finalize_published_ledger(
        existing_ledger,
        {"summer": same_summer, "winter": None},
        (),
        changed_editions=("summer",),
        state_path=state_path,
        write_state=True,
        changelogs_in_dir=changelogs_in,
        changelogs_out_dir=changelogs_out,
        promote_candidates_without_receipts=True,
    )
    assert noop.advanced_editions == []
    assert noop.retained_editions == ["summer"]
    assert noop.ledger_changed is False
    assert noop.wrote_ledger is False
    assert noop.promoted_changelogs == []
    assert not (changelogs_out / "CHANGELOG_SUMMER.md").exists()

    # Symlink / junction guard still applies in Phase A handoff mode before writing ledger
    cand_summer_new = _sample_edition_state(
        package_version="1.62-2026.52",
        payload_sha256=hashlib.sha256(b"summer-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-new").hexdigest(),
    )
    symlink_target = (changelogs_in / "CHANGELOG_SUMMER.md").resolve()

    def _fake_is_symlink(self: Path) -> bool:
        return self.resolve() == symlink_target

    monkeypatch.setattr(Path, "is_symlink", _fake_is_symlink)
    with pytest.raises(ValueError, match="Symlinked source changelog"):
        finalize_published_ledger(
            existing_ledger,
            {"summer": cand_summer_new, "winter": None},
            (),
            changed_editions=("summer",),
            state_path=state_path,
            write_state=True,
            changelogs_in_dir=changelogs_in,
            changelogs_out_dir=changelogs_out,
            promote_candidates_without_receipts=True,
        )
    assert load_published_ledger(state_path) == existing_ledger


def test_finalize_ledger_cloud_phase_b_partial_failure_advances_only_succeeded_edition(
    tmp_path: Path,
) -> None:
    prior_summer = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"summer-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-old").hexdigest(),
        anchor_date="2026-07-15",
    )
    prior_winter = _sample_edition_state(
        package_version="1.62-2026.50",
        payload_sha256=hashlib.sha256(b"winter-old").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snap-old").hexdigest(),
        anchor_date="2026-01-15",
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_summer, "winter": prior_winter})

    cand_summer = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"summer-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"summer-snap-new").hexdigest(),
        anchor_date="2026-07-15",
    )
    cand_winter = _sample_edition_state(
        package_version="1.62-2026.51",
        payload_sha256=hashlib.sha256(b"winter-new").hexdigest(),
        snapshot_sha256=hashlib.sha256(b"winter-snap-new").hexdigest(),
        anchor_date="2026-01-15",
    )

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(existing_ledger, state_path)

    changelogs_in = tmp_path / "dist" / "changelogs"
    changelogs_out = tmp_path / "repo"
    changelogs_in.mkdir(parents=True)
    changelogs_out.mkdir(parents=True)
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# Summer 1.62-2026.51\n")
    (changelogs_in / "CHANGELOG_WINTER.md").write_bytes(b"# Winter 1.62-2026.51\n")
    (changelogs_out / "CHANGELOG_WINTER.md").write_bytes(b"# Winter 1.62-2026.50\n")

    summer_ok = _sample_receipt(
        edition="summer",
        ok=True,
        payload_sha256=cand_summer.payload_sha256,
        package_version=cand_summer.package_version,
        publishedfileid=3400000001,
    )
    winter_fail = _sample_receipt(
        edition="winter",
        ok=False,
        payload_sha256=cand_winter.payload_sha256,
        package_version=cand_winter.package_version,
        publishedfileid=3400000002,
    )

    result = finalize_published_ledger(
        existing_ledger,
        {"summer": cand_summer, "winter": cand_winter},
        [summer_ok, winter_fail],
        changed_editions=("summer", "winter"),
        state_path=state_path,
        write_state=True,
        changelogs_in_dir=changelogs_in,
        changelogs_out_dir=changelogs_out,
        promote_candidates_without_receipts=False,
    )

    assert result.advanced_editions == ["summer"]
    assert result.failed_editions == ["winter"]
    assert result.retained_editions == ["winter"]
    assert result.ledger_changed is True
    assert result.wrote_ledger is True
    assert result.ledger.editions["summer"] == cand_summer
    assert result.ledger.editions["winter"] == prior_winter
    assert result.promoted_changelogs == [changelogs_out / "CHANGELOG_SUMMER.md"]
    assert (changelogs_out / "CHANGELOG_SUMMER.md").read_bytes() == b"# Summer 1.62-2026.51\n"
    assert (changelogs_out / "CHANGELOG_WINTER.md").read_bytes() == b"# Winter 1.62-2026.50\n"
    assert load_published_ledger(state_path) == result.ledger
