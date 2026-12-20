"""Offline TDD unit and integration tests for Steam Guard TOTP and 4-key SteamCMD VDF prep."""

from __future__ import annotations

import re
from pathlib import Path

from ets2_realism.package import BuiltEditionPaths
from tests._fixtures import BASELINE_DIR, REPO_ROOT, clone_workshop

_VDF_KEY_RE = re.compile(r'^\s*"([^"]+)"\s+"')


def test_tracer_end_to_end_dir_prep_real_changelog_and_totp(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """End-to-end PUB-01 tracer: cloned Workshop dir + real CHANGELOG_SUMMER.md -> VDF + TOTP."""
    from ets2_realism.publish.totp import mint_steam_totp
    from ets2_realism.publish.vdf import (
        FORBIDDEN_UPDATE_VDF_KEYS,
        MAX_CHANGENOTE_UTF8_BYTES,
        parse_vdf_publishedfileid,
        prepare_steamcmd_upload,
    )

    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_summer",
    )
    staging_dir = tmp_path / "staged_summer"
    vdf_path = tmp_path / "vdf_out" / "workshop.vdf"
    changelog_md = (REPO_ROOT / "CHANGELOG_SUMMER.md").read_text("utf-8")

    result = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3123456789,
        source_workshop_dir=source_workshop,
        staging_dir=staging_dir,
        vdf_path=vdf_path,
        changenote_markdown=changelog_md,
        layout="dir",
        baseline_dir=BASELINE_DIR,
    )

    assert result.edition == "summer"
    assert result.layout == "dir"
    assert result.publishedfileid == 3123456789
    assert result.validation_ok is True
    assert result.changenote_truncated is True
    assert 1 <= result.changenote_bytes <= MAX_CHANGENOTE_UTF8_BYTES
    assert result.universal_zip_sha256 is None
    assert result.staged_file_count == session_core_editions["summer"].workshop_file_count
    assert result.vdf_path == vdf_path.resolve()
    assert result.contentfolder == staging_dir.resolve()
    assert not result.vdf_path.is_relative_to(result.contentfolder)

    raw_vdf = vdf_path.read_bytes()
    assert not raw_vdf.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_vdf
    assert raw_vdf.endswith(b"\n")

    vdf_text = raw_vdf.decode("utf-8")
    assert parse_vdf_publishedfileid(vdf_text) == 3123456789

    emitted_keys = [
        match.group(1)
        for line in vdf_text.splitlines()
        if (match := _VDF_KEY_RE.match(line)) is not None
    ]
    assert emitted_keys == ["appid", "publishedfileid", "contentfolder", "changenote"]
    for forbidden in FORBIDDEN_UPDATE_VDF_KEYS:
        assert f'"{forbidden}"' not in vdf_text

    totp = mint_steam_totp(
        "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        clock=lambda: 59.0,
    )
    assert totp.code == "PV9M4"
    assert totp.timestamp == 59
    assert totp.waited_for_boundary is False
