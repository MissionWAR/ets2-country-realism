"""Offline TDD unit and integration tests for Steam Guard TOTP and 4-key SteamCMD VDF prep."""

from __future__ import annotations

import ast
import base64
import concurrent.futures
import hashlib
import http.client
import math
import os
import re
import stat
import subprocess
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import pytest
from pydantic import ValidationError

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish import steamcmd as steamcmd_module
from ets2_realism.publish import totp as totp_module
from ets2_realism.publish import vdf as vdf_module
from ets2_realism.publish.steamcmd import (
    MAX_DIAGNOSTIC_LINES,
    REDACTED_TOKEN,
    SteamAuthMode,
    SteamCmdCredentials,
    SteamCmdPublishReceipt,
    classify_auth_failure,
    decode_config_vdf_b64,
    evaluate_steamcmd_output,
    extract_allowlisted_diagnostics,
    load_publish_receipt,
    render_steamcmd_runscript,
    run_steamcmd_publish,
    scrub_steamcmd_output,
    secure_shred_file,
    serialize_receipt_bytes,
    validate_runscript_token,
    write_publish_receipt,
)
from ets2_realism.publish.totp import (
    BOUNDARY_SAFETY_MARGIN_SECONDS,
    STEAM_TOTP_ALPHABET,
    STEAM_TOTP_DIGITS,
    decode_shared_secret,
    generate_steam_totp_code,
    mint_steam_totp,
)
from ets2_realism.publish.vdf import (
    ETS2_APP_ID,
    FORBIDDEN_UPDATE_VDF_KEYS,
    MAX_CHANGENOTE_UTF8_BYTES,
    WorkshopUpdateVdfSpec,
    assert_vdf_outside_contentfolder,
    escape_vdf_value,
    format_plain_text_changenote,
    parse_vdf_publishedfileid,
    prepare_steamcmd_upload,
    render_update_vdf,
    stage_workshop_contentfolder,
)
from tests._fixtures import BASELINE_DIR, REPO_ROOT, clone_workshop

_VDF_KEY_RE = re.compile(r'^\s*"([^"]+)"\s+"')


def test_tracer_end_to_end_dir_prep_real_changelog_and_totp(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """End-to-end PUB-01 tracer: cloned Workshop dir + real CHANGELOG_SUMMER.md -> VDF + TOTP."""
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

    totp_t59 = mint_steam_totp(
        "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        min_remaining_seconds=0.0,
        clock=lambda: 59.0,
    )
    assert totp_t59.code == "PV9M4"
    assert totp_t59.timestamp == 59
    assert totp_t59.waited_for_boundary is False

    totp_t35 = mint_steam_totp(
        "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        clock=lambda: 35.0,
    )
    assert totp_t35.code == "PV9M4"
    assert totp_t35.timestamp == 35
    assert totp_t35.waited_for_boundary is False


def test_vdf_layout_zip_stages_two_files_validates_and_is_byte_idempotent(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """--layout zip writes strictly versions.sii + deterministic universal.zip and is idempotent."""
    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_summer_zip",
    )
    staging_dir = tmp_path / "staged_zip"
    vdf_path = tmp_path / "vdf_out" / "workshop_zip.vdf"
    changelog_md = "# Summer Update\n\n- Updated **EU** diesel prices (`petrol_95`).\n"

    first = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3987654321,
        source_workshop_dir=source_workshop,
        staging_dir=staging_dir,
        vdf_path=vdf_path,
        changenote_markdown=changelog_md,
        layout="zip",
        baseline_dir=BASELINE_DIR,
    )

    root_entries = sorted(p.name for p in staging_dir.iterdir())
    assert root_entries == ["universal.zip", "versions.sii"]
    assert not (staging_dir / "universal").exists()
    assert first.layout == "zip"
    assert first.staged_file_count == 2
    assert first.validation_ok is True
    assert first.changenote_truncated is False
    assert first.universal_zip_sha256 is not None
    assert len(first.universal_zip_sha256) == 64

    zip_path = staging_dir / "universal.zip"
    zip_bytes_first = zip_path.read_bytes()
    vdf_bytes_first = vdf_path.read_bytes()
    assert hashlib.sha256(zip_bytes_first).hexdigest() == first.universal_zip_sha256

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        names = [info.filename for info in infos]
        assert names == sorted(names)
        assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
        assert "manifest.sii" in names

    # Leave a stale file in staging_dir and re-run to prove clean recreate + byte idempotency.
    (staging_dir / "stale_residue.tmp").write_bytes(b"stale")
    second = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3987654321,
        source_workshop_dir=source_workshop,
        staging_dir=staging_dir,
        vdf_path=vdf_path,
        changenote_markdown=changelog_md,
        layout="zip",
        baseline_dir=BASELINE_DIR,
    )

    assert sorted(p.name for p in staging_dir.iterdir()) == ["universal.zip", "versions.sii"]
    assert second == first
    assert zip_path.read_bytes() == zip_bytes_first
    assert vdf_path.read_bytes() == vdf_bytes_first


def test_vdf_rejects_zero_and_negative_publishedfileid(tmp_path: Path) -> None:
    """Reject publishedfileid <= 0, bool/string IDs, and forbidden VDF metadata keys."""
    content_dir = tmp_path / "content"
    content_dir.mkdir()

    for bad_id in (0, -1, -999999):
        with pytest.raises(ValidationError):
            WorkshopUpdateVdfSpec(
                appid=ETS2_APP_ID,
                publishedfileid=bad_id,
                contentfolder=content_dir,
                changenote="Weekly update",
            )
        with pytest.raises(ValueError, match="publishedfileid"):
            prepare_steamcmd_upload(
                edition="summer",
                publishedfileid=bad_id,
                source_workshop_dir=content_dir,
                staging_dir=tmp_path / "stage",
                vdf_path=tmp_path / "out.vdf",
                changenote_markdown="Weekly update",
            )

    with pytest.raises(ValidationError):
        WorkshopUpdateVdfSpec.model_validate(
            {
                "appid": ETS2_APP_ID,
                "publishedfileid": True,
                "contentfolder": content_dir,
                "changenote": "Weekly update",
            }
        )
    with pytest.raises(ValidationError):
        WorkshopUpdateVdfSpec.model_validate(
            {
                "appid": ETS2_APP_ID,
                "publishedfileid": "3123456789",
                "contentfolder": content_dir,
                "changenote": "Weekly update",
            }
        )
    for forbidden_key in FORBIDDEN_UPDATE_VDF_KEYS:
        with pytest.raises(ValidationError):
            WorkshopUpdateVdfSpec.model_validate(
                {
                    "appid": ETS2_APP_ID,
                    "publishedfileid": 3123456789,
                    "contentfolder": content_dir,
                    "changenote": "Weekly update",
                    forbidden_key: "should-fail",
                }
            )

    bad_vdfs = [
        '"workshopitem"\n{\n\t"publishedfileid"\t\t"0"\n}\n',
        '"workshopitem"\n{\n\t"publishedfileid"\t\t"-5"\n}\n',
        '"workshopitem"\n{\n\t"appid"\t\t"227300"\n}\n',
        '"workshopitem"\n{\n\t"publishedfileid"\t\t"12"\n\t"publishedfileid"\t\t"34"\n}\n',
        '"workshopitem"\n{\n\t"publishedfileid"\t\t"abc"\n}\n',
    ]
    for raw in bad_vdfs:
        with pytest.raises(ValueError):
            parse_vdf_publishedfileid(raw)


def test_vdf_rejects_vdf_inside_or_equal_to_contentfolder(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """VDF placed inside or equal to contentfolder raises ValueError referencing SCS 00003."""
    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "src_outside",
    )
    staging_dir = tmp_path / "stage_outside"
    bad_vdf_paths = [
        staging_dir,
        staging_dir / "workshop.vdf",
        staging_dir / "universal" / "workshop.vdf",
    ]
    for bad_vdf in bad_vdf_paths:
        with pytest.raises(ValueError, match="00003"):
            assert_vdf_outside_contentfolder(bad_vdf, staging_dir)
        with pytest.raises(ValueError, match="00003"):
            prepare_steamcmd_upload(
                edition="summer",
                publishedfileid=3123456789,
                source_workshop_dir=source_workshop,
                staging_dir=staging_dir,
                vdf_path=bad_vdf,
                changenote_markdown="Weekly update",
                baseline_dir=BASELINE_DIR,
            )
    assert not (staging_dir / "workshop.vdf").exists()
    assert not (staging_dir / "universal" / "workshop.vdf").exists()


def test_vdf_escapes_backslashes_and_quotes_preserves_lf_and_rejects_control_chars(
    tmp_path: Path,
) -> None:
    """Verify KeyValues escaping, literal LF preservation, spoofing immunity, and control ban."""
    assert escape_vdf_value(r"D:\ETS2\stage\summer") == r"D:\\ETS2\\stage\\summer"
    assert escape_vdf_value('say "hello"') == r"say \"hello\""
    assert escape_vdf_value("line1\r\nline2\rline3") == "line1\nline2\nline3"

    for bad_ctrl in ("\x00", "\x07", "\x1b", "\x7f", "\t"):
        with pytest.raises(ValueError, match="control"):
            escape_vdf_value(f"bad{bad_ctrl}value")
        with pytest.raises(ValidationError):
            WorkshopUpdateVdfSpec(
                appid=ETS2_APP_ID,
                publishedfileid=12345,
                contentfolder=tmp_path / "stage",
                changenote=f"bad{bad_ctrl}value",
            )

    spec = WorkshopUpdateVdfSpec(
        appid=ETS2_APP_ID,
        publishedfileid=777777,
        contentfolder=tmp_path / "stage_escape",
        changenote='Line 1 with "quotes"\n\t"publishedfileid"\t\t"999"\nLine 3'.replace("\t", " "),
    )
    rendered = render_update_vdf(spec)
    assert "\\n" not in rendered
    assert 'Line 1 with \\"quotes\\"\n' in rendered
    assert parse_vdf_publishedfileid(rendered) == 777777


def test_changenote_multibyte_utf8_truncation_and_empty_rejection() -> None:
    """Enforce UTF-8 byte budget on multi-byte characters, Markdown cleanup, and empty rejection."""
    for empty_md in ("", "   \n\t  ", "###   \n**  **\n>  "):
        with pytest.raises(ValueError, match="empty"):
            format_plain_text_changenote(empty_md)

    sample_md = (
        "# ETS2 Country Realism — Summer\n\n"
        "> See [Release Notes](https://example.com/notes)\n"
        "* **`DE`** (`germany`): `petrol_95` and __tier3_curated_baseline__\n"
        "+ Updated € / ö prices\n\n\n\n"
        "Done.\n"
    )
    plain, truncated = format_plain_text_changenote(sample_md)
    assert truncated is False
    assert "#" not in plain
    assert "`" not in plain
    assert "**" not in plain
    assert "__" not in plain
    assert "Release Notes (https://example.com/notes)" in plain
    assert "- DE (germany): petrol_95 and tier3_curated_baseline" in plain
    assert "- Updated € / ö prices" in plain
    assert "\n\n\n" not in plain

    with pytest.raises(TypeError):
        cast(Any, format_plain_text_changenote)(sample_md, edition="summer")

    # Multi-line multi-byte UTF-8 truncation <= 8,000 bytes
    multi_lines = "\n".join(f"- Line {i:04d}: €1.85 — Österreich 🚛" for i in range(400))
    trunc_multi, was_trunc = format_plain_text_changenote(multi_lines)
    assert was_trunc is True
    trunc_bytes = trunc_multi.encode("utf-8")
    assert len(trunc_bytes) <= MAX_CHANGENOTE_UTF8_BYTES
    assert trunc_bytes.decode("utf-8") == trunc_multi
    assert "truncated" in trunc_multi

    # Single massive multi-byte line must truncate cleanly on UTF-8 code-point boundary
    huge_single_line = "🚛—ö€" * 3_000
    trunc_single, was_trunc_single = format_plain_text_changenote(huge_single_line)
    assert was_trunc_single is True
    single_bytes = trunc_single.encode("utf-8")
    assert len(single_bytes) <= MAX_CHANGENOTE_UTF8_BYTES
    assert single_bytes.decode("utf-8") == trunc_single


def test_changenote_strips_italic_asterisks_while_preserving_bullets_arithmetic_and_globs() -> None:
    """Strip inline *italic* and ***bold italic*** spans without harming bullets, math, or globs."""
    sample_md = (
        "* Leading *italic* bullet with *a* single char and (*italic*) plus *italic*, done\n"
        "- Emphasis: ***bold italic*** and *two words*\n"
        "- Math stays intact: 2 * 3 * 4 and 2*3*4\n"
        "- Globs stay intact: def/sign/board/*.sii and locale/*.sii\n"
    )
    plain, truncated = format_plain_text_changenote(sample_md)
    assert truncated is False
    lines = plain.splitlines()
    assert lines == [
        "- Leading italic bullet with a single char and (italic) plus italic, done",
        "- Emphasis: bold italic and two words",
        "- Math stays intact: 2 * 3 * 4 and 2*3*4",
        "- Globs stay intact: def/sign/board/*.sii and locale/*.sii",
    ]


def test_vdf_staging_rejects_symlinks_junctions_overlap_and_validator_failures(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject symlinks, junctions, empty universal/, overlap, and SCS validator failures."""
    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "src_guards",
    )

    # Source/staging overlap rejected before mutating source
    with pytest.raises(ValueError, match="overlap"):
        stage_workshop_contentfolder(source_workshop, source_workshop, layout="dir")
    with pytest.raises(ValueError, match="overlap"):
        stage_workshop_contentfolder(source_workshop, source_workshop / "sub", layout="zip")

    # Empty universal/ directory rejected in both dir and zip layouts
    empty_src = tmp_path / "empty_workshop"
    (empty_src / "universal").mkdir(parents=True)
    (empty_src / "versions.sii").write_text(
        (source_workshop / "versions.sii").read_text("utf-8"), encoding="utf-8"
    )
    for layout in ("dir", "zip"):
        with pytest.raises(ValueError, match="empty"):
            stage_workshop_contentfolder(
                empty_src,
                tmp_path / f"stage_empty_{layout}",
                layout=layout,
            )

    # Simulated directory junction inside universal/ rejected in both dir and zip layouts
    junction_target = (source_workshop / "universal" / "def").resolve()

    def _fake_is_junction(self: Path) -> bool:
        return self.resolve() == junction_target

    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_junction", _fake_is_junction, raising=False)
        for layout in ("dir", "zip"):
            with pytest.raises(ValueError, match="junction"):
                stage_workshop_contentfolder(
                    source_workshop,
                    tmp_path / f"stage_junc_{layout}",
                    layout=layout,
                )

    # Simulated file symlink inside universal/ rejected in both dir and zip layouts
    symlink_target = (source_workshop / "universal" / "manifest.sii").resolve()

    def _fake_is_symlink(self: Path) -> bool:
        try:
            return self.resolve() == symlink_target
        except OSError:
            return False

    with monkeypatch.context() as mp:
        mp.setattr(Path, "is_symlink", _fake_is_symlink)
        for layout in ("dir", "zip"):
            with pytest.raises(ValueError, match=r"[Ss]ymlink"):
                stage_workshop_contentfolder(
                    source_workshop,
                    tmp_path / f"stage_sym_{layout}",
                    layout=layout,
                )

    # Invalid Workshop tree (corrupted manifest.sii) aborts BEFORE vdf_path is written
    broken_src = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "broken_workshop",
    )
    (broken_src / "universal" / "manifest.sii").write_text(
        "NOT A VALID SII FILE\n", encoding="utf-8"
    )
    vdf_never_written = tmp_path / "never_written" / "workshop.vdf"
    with pytest.raises(ValueError, match="Offline SCS Validation"):
        prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=3123456789,
            source_workshop_dir=broken_src,
            staging_dir=tmp_path / "stage_broken",
            vdf_path=vdf_never_written,
            changenote_markdown="Weekly update",
            layout="dir",
            baseline_dir=BASELINE_DIR,
        )
    assert not vdf_never_written.exists()


def test_totp_known_rfc6238_steam_guard_vectors() -> None:
    """Verify exact 5-char Steam Guard HMAC-SHA1 outputs for RFC 6238 SHA-1 test seed."""
    seed_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    assert decode_shared_secret(seed_b64) == b"12345678901234567890"
    assert decode_shared_secret(f"  {seed_b64}\n") == b"12345678901234567890"

    vectors = (
        (0.0, "GG5F5"),
        (59.0, "PV9M4"),
        (1_111_111_109.0, "PY4YB"),
    )
    for ts, expected in vectors:
        code = generate_steam_totp_code(seed_b64, timestamp=ts)
        assert code == expected
        assert len(code) == STEAM_TOTP_DIGITS
        assert all(ch in STEAM_TOTP_ALPHABET for ch in code)


def test_totp_waits_across_30s_boundary_when_remaining_under_threshold() -> None:
    """Wait remaining + 0.25s and re-read clock when <5s remain in the 30s TOTP window."""
    seed_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    ticks = iter([27.0, 30.25])
    slept: list[float] = []

    result = mint_steam_totp(
        seed_b64,
        clock=lambda: next(ticks),
        sleeper=slept.append,
    )

    assert slept == [pytest.approx(3.0 + BOUNDARY_SAFETY_MARGIN_SECONDS)]
    assert result.waited_for_boundary is True
    assert result.timestamp == 30
    assert result.seconds_remaining == pytest.approx(29.75)
    assert result.code == "PV9M4"


def test_totp_does_not_wait_when_remaining_meets_or_exceeds_threshold() -> None:
    """Do not sleep when seconds remaining meets or exceeds min_remaining_seconds."""
    seed_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    for ts, expected_remaining in ((24.0, 6.0), (25.0, 5.0)):
        slept: list[float] = []
        result = mint_steam_totp(
            seed_b64,
            clock=lambda t=ts: t,
            sleeper=slept.append,
        )
        assert slept == []
        assert result.waited_for_boundary is False
        assert result.timestamp == int(ts)
        assert result.seconds_remaining == pytest.approx(expected_remaining)
        assert result.code == "GG5F5"


def test_totp_rejects_empty_and_invalid_secret_without_echoing_secret_material() -> None:
    """Empty, whitespace, and malformed base64 secrets fail safely without echoing secret text."""
    for empty_secret in ("", "   ", "\t\n  "):
        with pytest.raises(ValueError):
            decode_shared_secret(empty_secret)
        with pytest.raises(ValueError):
            mint_steam_totp(empty_secret, clock=lambda: 35.0)

    sentinel = "SUPER_SECRET_NOT_BASE64!!!"
    with pytest.raises(ValueError) as exc_info:
        generate_steam_totp_code(sentinel, timestamp=35.0)
    assert sentinel not in str(exc_info.value)
    assert sentinel not in repr(exc_info.value)
    assert "SUPER_SECRET" not in str(exc_info.value)
    assert exc_info.value.__cause__ is None


def test_totp_rejects_negative_nan_inf_timestamp_and_invalid_threshold() -> None:
    """Reject negative, NaN, Inf, and 64-bit-overflow timestamps plus out-of-range thresholds."""
    seed_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    bad_timestamps: tuple[float, ...] = (
        -1.0,
        -0.001,
        math.nan,
        math.inf,
        -math.inf,
        (1 << 64) * 30 - 1,
        float(1 << 64) * 30,
        1e25,
        10**400,
    )
    for bad_ts in bad_timestamps:
        with pytest.raises(ValueError, match="timestamp"):
            generate_steam_totp_code(seed_b64, timestamp=bad_ts)
        with pytest.raises(ValueError, match="timestamp"):
            mint_steam_totp(seed_b64, clock=lambda t=bad_ts: t, sleeper=lambda _: None)

    for bad_threshold in (-0.1, 30.0, 35.0, math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError, match="min_remaining_seconds"):
            mint_steam_totp(
                seed_b64,
                min_remaining_seconds=bad_threshold,
                clock=lambda: 35.0,
                sleeper=lambda _: None,
            )

    # Also validate post-sleep clock() result
    bad_post_ticks = iter([27.0, math.nan])
    with pytest.raises(ValueError, match="timestamp"):
        mint_steam_totp(
            seed_b64,
            clock=lambda: next(bad_post_ticks),
            sleeper=lambda _: None,
        )


def test_publish_totp_and_vdf_have_no_print_or_logging_and_sorted_all() -> None:
    """Enforce zero print()/logging calls, clean AST imports, and RUF022-sorted __all__."""
    assert totp_module.__all__ == sorted(totp_module.__all__)
    assert vdf_module.__all__ == sorted(vdf_module.__all__)

    forbidden_imports = {"logging", "httpx", "openpyxl"}
    forbidden_subpackages = {"fetch", "merge", "audit", "cli"}

    for rel_path in (
        Path("src/ets2_realism/publish/totp.py"),
        Path("src/ets2_realism/publish/vdf.py"),
    ):
        source = (REPO_ROOT / rel_path).read_text("utf-8")
        tree = ast.parse(source, filename=str(rel_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".", 1)[0]
                    assert root not in forbidden_imports, f"Forbidden import {alias.name}"
                    if alias.name.startswith("ets2_realism."):
                        subpkg = alias.name.split(".")[1]
                        assert subpkg not in forbidden_subpackages, f"DAG breach: {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                root = node.module.split(".", 1)[0]
                assert root not in forbidden_imports, f"Forbidden import from {node.module}"
                if node.module.startswith("ets2_realism."):
                    subpkg = node.module.split(".")[1]
                    assert subpkg not in forbidden_subpackages, f"DAG breach: {node.module}"
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
            ):
                pytest.fail(f"Domain module {rel_path} must not call print()")


def test_prepare_steamcmd_upload_isolated_targets_concurrent_safe(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """Parallel prepare_steamcmd_upload calls targeting distinct directories never interfere."""
    summer_src = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "src_conc_summer",
    )
    winter_src = clone_workshop(
        session_core_editions["winter"].workshop_dir,
        tmp_path / "src_conc_winter",
    )

    def _run_summer() -> vdf_module.PreparedSteamCmdUpload:
        return prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=3111111111,
            source_workshop_dir=summer_src,
            staging_dir=tmp_path / "stage_conc_summer",
            vdf_path=tmp_path / "vdf_conc" / "summer.vdf",
            changenote_markdown="# Summer\n- Parallel dir run\n",
            layout="dir",
            baseline_dir=BASELINE_DIR,
        )

    def _run_winter() -> vdf_module.PreparedSteamCmdUpload:
        return prepare_steamcmd_upload(
            edition="winter",
            publishedfileid=3222222222,
            source_workshop_dir=winter_src,
            staging_dir=tmp_path / "stage_conc_winter",
            vdf_path=tmp_path / "vdf_conc" / "winter.vdf",
            changenote_markdown="# Winter\n- Parallel zip run\n",
            layout="zip",
            baseline_dir=BASELINE_DIR,
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        fut_summer = pool.submit(_run_summer)
        fut_winter = pool.submit(_run_winter)
        res_summer = fut_summer.result()
        res_winter = fut_winter.result()

    assert res_summer.edition == "summer"
    assert res_summer.layout == "dir"
    assert res_summer.publishedfileid == 3111111111
    assert res_summer.validation_ok is True
    assert parse_vdf_publishedfileid(res_summer.vdf_path.read_text("utf-8")) == 3111111111

    assert res_winter.edition == "winter"
    assert res_winter.layout == "zip"
    assert res_winter.publishedfileid == 3222222222
    assert res_winter.validation_ok is True
    assert res_winter.staged_file_count == 2
    assert res_winter.universal_zip_sha256 is not None
    assert parse_vdf_publishedfileid(res_winter.vdf_path.read_text("utf-8")) == 3222222222


def test_tracer_end_to_end_steamcmd_totp_bootstrap_ordering_shred_and_receipt(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """End-to-end PUB-02 tracer: +quit BEFORE TOTP, 0600 shredded +runscript, scrubbed receipt."""
    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "src_tracer_steamcmd",
    )
    staging_dir = tmp_path / "stage_tracer_steamcmd"
    vdf_path = tmp_path / "vdf_tracer" / "workshop.vdf"
    prepared = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3123456789,
        source_workshop_dir=source_workshop,
        staging_dir=staging_dir,
        vdf_path=vdf_path,
        changenote_markdown="# Summer Release\n- Fuel price update\n",
        layout="dir",
        baseline_dir=BASELINE_DIR,
    )

    runner_temp = tmp_path / "runner_temp"
    runner_temp.mkdir()
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    username = "ets2r_bot_account"
    password = "Sup3rSecret!Password99"
    shared_secret_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="

    events: list[str] = []
    captured_runscript_text: list[str] = []
    captured_runscript_paths: list[Path] = []
    captured_upload_args: list[list[str]] = []
    posix_modes: list[int] = []

    def _on_dynamic_secret(code: str) -> None:
        events.append(f"dynamic_secret:{code}")

    def _fake_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            events.append("bootstrap:+quit")
            return subprocess.CompletedProcess(
                args=argv,
                returncode=0,
                stdout="Redirecting stderr...\nSteam Console Client\n",
                stderr="",
            )

        assert len(argv) == 3
        assert argv[0] == str(fake_steamcmd)
        assert argv[1] == "+runscript"
        events.append("upload:+runscript")
        captured_upload_args.append(argv)

        script_path = Path(argv[2])
        captured_runscript_paths.append(script_path)
        assert script_path.is_file()
        assert script_path.resolve().is_relative_to(runner_temp.resolve())
        if os.name == "posix":
            posix_modes.append(stat.S_IMODE(script_path.stat().st_mode))
        captured_runscript_text.append(script_path.read_text("utf-8"))

        stdout = (
            f"Logging in user '{username}' to Steam Public...OK\n"
            f"Debug echo: {password} {shared_secret_b64} PV9M4\n"
            "Waiting for user info...OK\n"
            "Preparing update...\n"
            "Uploading content...\n"
            "PublishedFileID: 3123456789\n"
            "Success.\n"
        )
        return subprocess.CompletedProcess(args=argv, returncode=0, stdout=stdout, stderr="")

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=prepared.vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username=username,
            password=password,
            shared_secret_b64=shared_secret_b64,
        ),
        layout="dir",
        temp_root=runner_temp,
        min_totp_remaining_seconds=0.0,
        on_dynamic_secret=_on_dynamic_secret,
        runner=_fake_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: pytest.fail("Should not sleep when min_totp_remaining_seconds=0.0"),
    )

    assert events == ["bootstrap:+quit", "dynamic_secret:PV9M4", "upload:+runscript"]
    assert len(captured_upload_args) == 1
    for token in captured_upload_args[0]:
        assert password not in token
        assert shared_secret_b64 not in token
        assert "PV9M4" not in token

    assert len(captured_runscript_text) == 1
    runscript_lines = captured_runscript_text[0].splitlines()
    assert runscript_lines[0] == "@ShutdownOnFailedCommand 1"
    assert runscript_lines[1] == "@NoPromptForPassword 1"
    assert runscript_lines[2] == f'login "{username}" "{password}" "PV9M4"'
    assert runscript_lines[3] == f'workshop_build_item "{prepared.vdf_path.resolve()}"'
    assert runscript_lines[4] == "quit"

    if os.name == "posix":
        assert posix_modes == [0o600]

    assert not captured_runscript_paths[0].exists()
    assert list(runner_temp.iterdir()) == []

    assert receipt.ok is True
    assert receipt.exit_code == 0
    assert receipt.bootstrap_exit_code == 0
    assert receipt.success_confirmed is True
    assert receipt.publishedfileid_confirmed is True
    assert receipt.vdf_publishedfileid_matched is True
    assert receipt.auth_failure_reason is None

    serialized = serialize_receipt_bytes(receipt).decode("utf-8")
    for leaked in (username, password, shared_secret_b64, "PV9M4"):
        assert leaked not in serialized


def _write_minimal_test_vdf(tmp_path: Path, publishedfileid: int = 3123456789) -> Path:
    content_dir = tmp_path / "content_dir"
    content_dir.mkdir(parents=True, exist_ok=True)
    vdf_path = tmp_path / "vdf_outer" / "workshop.vdf"
    spec = WorkshopUpdateVdfSpec(
        appid=ETS2_APP_ID,
        publishedfileid=publishedfileid,
        contentfolder=content_dir,
        changenote="Weekly automated update",
    )
    return vdf_module.write_update_vdf(spec, vdf_path)


def test_steamcmd_config_vdf_uses_isolated_temp_home_and_never_mutates_real_home(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """config_vdf writes 0600 copies in isolated 0700 temp HOME and never touches real HOME."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    runner_temp = tmp_path / "runner_temp"
    runner_temp.mkdir()

    # Canary file inside monkeypatched real HOME must remain byte-identical
    real_home = tmp_path / "real_home"
    canary_vdf = real_home / ".local" / "share" / "Steam" / "config" / "config.vdf"
    canary_vdf.parent.mkdir(parents=True)
    canary_bytes = b'"InstallConfigStore"\n{\n\t"Canary"\t"DO_NOT_TOUCH"\n}\n'
    canary_vdf.write_bytes(canary_bytes)

    def _fake_home() -> Path:
        return real_home

    monkeypatch.setattr(Path, "home", staticmethod(_fake_home))
    monkeypatch.setenv("HOME", str(real_home))

    connect_token = "a1b2c3d4e5f60718293a4b5c6d7e8f90deadbeef1234"
    config_vdf_plain = (
        '"InstallConfigStore"\n'
        "{\n"
        '\t"Software"\n'
        "\t{\n"
        '\t\t"Valve"\n'
        "\t\t{\n"
        '\t\t\t"Steam"\n'
        "\t\t\t{\n"
        '\t\t\t\t"ConnectCache"\n'
        "\t\t\t\t{\n"
        f'\t\t\t\t\t"76561198446171414"\t\t"{connect_token}"\n'
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t}\n"
        "}\n"
    ).encode()
    config_vdf_b64 = base64.b64encode(config_vdf_plain).decode("ascii")

    seen_envs: list[dict[str, str]] = []
    seen_runscripts: list[str] = []
    seen_config_copies: list[Path] = []
    totp_called: list[str] = []

    def _forbid_totp(*args: object, **kwargs: object) -> object:
        _ = (args, kwargs)
        totp_called.append("called")
        raise AssertionError("mint_steam_totp must not be called in config_vdf mode")

    monkeypatch.setattr(steamcmd_module, "mint_steam_totp", _forbid_totp)

    def _fake_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, check)
        assert env is not None
        env_dict = dict(env)
        seen_envs.append(env_dict)
        tmp_home = Path(env_dict["HOME"])
        assert tmp_home.resolve() != real_home.resolve()
        assert tmp_home.resolve().is_relative_to(runner_temp.resolve())
        assert (
            Path(env_dict["XDG_DATA_HOME"]).resolve() == (tmp_home / ".local" / "share").resolve()
        )

        xdg_cfg = tmp_home / ".local" / "share" / "Steam" / "config" / "config.vdf"
        legacy_cfg = tmp_home / "Steam" / "config" / "config.vdf"
        assert xdg_cfg.read_bytes() == config_vdf_plain
        assert legacy_cfg.read_bytes() == config_vdf_plain
        if os.name == "posix":
            assert stat.S_IMODE(xdg_cfg.stat().st_mode) == 0o600
            assert stat.S_IMODE(legacy_cfg.stat().st_mode) == 0o600
            assert stat.S_IMODE(tmp_home.stat().st_mode) == 0o700
        seen_config_copies.extend([xdg_cfg, legacy_cfg])

        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        script_path = Path(argv[2])
        seen_runscripts.append(script_path.read_text("utf-8"))
        stdout = (
            "Logging in user 'cached_user' to Steam Public...OK\n"
            f'"ConnectCache" "{connect_token}"\n'
            "Preparing update...\n"
            "PublishedFileID: 3123456789\n"
            "Success.\n"
        )
        return subprocess.CompletedProcess(args=argv, returncode=0, stdout=stdout, stderr="")

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="config_vdf",
        credentials=SteamCmdCredentials(
            username="cached_user",
            config_vdf_b64=config_vdf_b64,
        ),
        layout="dir",
        temp_root=runner_temp,
        on_dynamic_secret=lambda code: totp_called.append(code),
        runner=_fake_runner,
    )

    assert receipt.ok is True
    assert receipt.auth_mode == "config_vdf"
    assert totp_called == []
    assert canary_vdf.read_bytes() == canary_bytes
    assert len(seen_runscripts) == 1
    assert 'login "cached_user"\n' in seen_runscripts[0]
    assert all(not p.exists() for p in seen_config_copies)
    assert list(runner_temp.iterdir()) == []

    serialized = serialize_receipt_bytes(receipt).decode("utf-8")
    assert connect_token not in serialized
    assert "cached_user" not in serialized

    # Also verify optional password is supported cleanly in config_vdf runscript rendering
    script_with_pw = render_steamcmd_runscript(
        auth_mode="config_vdf",
        username="cached_user",
        password="OptionalPassword123",
        vdf_path=vdf_path,
    )
    assert 'login "cached_user" "OptionalPassword123"\n' in script_with_pw


def test_steamcmd_shreds_zero_bytes_before_unlink_on_timeout_and_oserror(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Zero-byte overwrite precedes unlink() even on TimeoutExpired and OSError."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    runner_temp = tmp_path / "runner_temp_err"
    runner_temp.mkdir()

    secret_pw = "TimeoutSecretPw!88"
    secret_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    config_vdf_b64 = base64.b64encode(b'"InstallConfigStore"\n{\n\t"Token"\t"abc"\n}\n').decode(
        "ascii"
    )

    # Spy on Path.unlink to verify file contents are strictly zero bytes right before unlink
    shred_observations: list[tuple[str, bytes]] = []
    real_unlink = Path.unlink

    def _spying_unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name in {"upload.runscript", "config.vdf"} and self.is_file():
            shred_observations.append((self.name, self.read_bytes()))
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", _spying_unlink)

    # Case 1: TimeoutExpired during TOTP upload with secret-bearing bytes output
    def _timeout_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        raise subprocess.TimeoutExpired(
            cmd=argv,
            timeout=10.0,
            output=f"Uploading content... {secret_pw} PV9M4".encode(),
            stderr=f"ERROR! hung for {secret_b64}".encode(),
        )

    receipt_timeout = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="timeout_user",
            password=secret_pw,
            shared_secret_b64=secret_b64,
        ),
        temp_root=runner_temp,
        min_totp_remaining_seconds=0.0,
        runner=_timeout_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )

    assert receipt_timeout.ok is False
    assert receipt_timeout.exit_code == -1
    assert receipt_timeout.bootstrap_exit_code == 0
    assert receipt_timeout.error_summary is not None
    assert "timed out" in receipt_timeout.error_summary.lower()
    assert list(runner_temp.iterdir()) == []
    assert any(
        name == "upload.runscript" and len(data) > 0 and set(data) == {0}
        for name, data in shred_observations
    )
    serialized_timeout = serialize_receipt_bytes(receipt_timeout).decode("utf-8")
    for leaked in ("timeout_user", secret_pw, secret_b64, "PV9M4"):
        assert leaked not in serialized_timeout

    # Case 2: OSError during config_vdf upload shreds both config.vdf copies + upload.runscript
    shred_observations.clear()

    def _oserror_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        raise OSError("steamcmd binary failed to spawn")

    receipt_oserror = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="winter",
        publishedfileid=3123456789,
        auth_mode="config_vdf",
        credentials=SteamCmdCredentials(
            username="oserror_user",
            config_vdf_b64=config_vdf_b64,
        ),
        temp_root=runner_temp,
        runner=_oserror_runner,
    )

    assert receipt_oserror.ok is False
    assert receipt_oserror.exit_code == -1
    assert receipt_oserror.bootstrap_exit_code == 0
    assert receipt_oserror.error_summary is not None
    assert list(runner_temp.iterdir()) == []
    shredded_names = [
        name for name, data in shred_observations if len(data) > 0 and set(data) == {0}
    ]
    assert shredded_names.count("config.vdf") == 2
    assert shredded_names.count("upload.runscript") == 1

    # Direct secure_shred_file on non-existent file is a clean no-op
    secure_shred_file(tmp_path / "does_not_exist.tmp")


def test_steamcmd_invokes_0600_chmod_and_uses_runner_temp_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Invoke os.chmod(..., 0o600) on all OSes and default temp_root to $RUNNER_TEMP."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    env_runner_temp = tmp_path / "gh_runner_temp"
    env_runner_temp.mkdir()
    monkeypatch.setenv("RUNNER_TEMP", str(env_runner_temp))

    chmod_calls: list[tuple[str, int]] = []
    real_chmod = os.chmod

    def _spy_chmod(path: os.PathLike[str] | str, mode: int) -> None:
        chmod_calls.append((Path(path).name, mode))
        real_chmod(path, mode)

    monkeypatch.setattr(os, "chmod", _spy_chmod)

    seen_script_parents: list[Path] = []

    def _fake_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        script_path = Path(argv[2])
        seen_script_parents.append(script_path.resolve())
        if os.name == "posix":
            assert stat.S_IMODE(script_path.stat().st_mode) == 0o600
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nSuccess.\n",
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="runner_user",
            password="RunnerPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=None,
        min_totp_remaining_seconds=0.0,
        runner=_fake_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )

    assert receipt.ok is True
    assert len(seen_script_parents) == 1
    assert seen_script_parents[0].is_relative_to(env_runner_temp.resolve())
    assert ("upload.runscript", 0o600) in chmod_calls
    assert list(env_runner_temp.iterdir()) == []


def test_steamcmd_rejects_runscript_injection_and_empty_or_invalid_credentials(
    tmp_path: Path,
) -> None:
    """Reject control/quote injection and empty/invalid credentials before spawning SteamCMD."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    runner_invoked = False

    def _never_called_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        nonlocal runner_invoked
        _ = (args, capture_output, text, encoding, errors, timeout, env, check)
        runner_invoked = True
        raise AssertionError("SteamCMD runner must not be invoked on invalid input")

    # Secret-redacting __repr__ / __str__
    creds = SteamCmdCredentials(
        username="my_real_user",
        password="MySecretPassword123",
        shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        config_vdf_b64="Y29uZmln",
    )
    for rendered in (repr(creds), str(creds)):
        assert REDACTED_TOKEN in rendered
        for secret_val in (
            "my_real_user",
            "MySecretPassword123",
            "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
            "Y29uZmln",
        ):
            assert secret_val not in rendered

    # Control chars and quotes rejected without echoing secret material
    for bad_char in ("\n", "\r", "\x00", '"'):
        secret_payload = f"TOP_SECRET{bad_char}INJECTED"
        with pytest.raises(ValueError) as exc_info:
            validate_runscript_token(secret_payload, field_name="password")
        assert "TOP_SECRET" not in str(exc_info.value)
        assert "INJECTED" not in str(exc_info.value)

        with pytest.raises(ValueError) as run_exc:
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="summer",
                publishedfileid=3123456789,
                auth_mode="totp",
                credentials=SteamCmdCredentials(
                    username="valid_user",
                    password=secret_payload,
                    shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
                ),
                runner=_never_called_runner,
            )
        assert "TOP_SECRET" not in str(run_exc.value)

    # Empty/whitespace/invalid base64 STEAM_CONFIG_VDF rejected without echoing secret
    for bad_vdf_b64 in ("", "   \n", "NOT_VALID_BASE64_SECRET!!!"):
        with pytest.raises(ValueError) as vdf_exc:
            decode_config_vdf_b64(bad_vdf_b64)
        assert "NOT_VALID_BASE64_SECRET" not in str(vdf_exc.value)
        assert vdf_exc.value.__cause__ is None

        with pytest.raises(ValueError):
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="summer",
                publishedfileid=3123456789,
                auth_mode="config_vdf",
                credentials=SteamCmdCredentials(
                    username="valid_user",
                    config_vdf_b64=bad_vdf_b64,
                ),
                runner=_never_called_runner,
            )

    # Missing/empty username, password, shared_secret_b64, and non-positive publishedfileid
    bad_totp_creds = [
        SteamCmdCredentials(
            username="   ", password="pw", shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
        ),
        SteamCmdCredentials(
            username="user", password="", shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
        ),
        SteamCmdCredentials(username="user", password="pw", shared_secret_b64="   "),
        SteamCmdCredentials(username="user", password="pw", shared_secret_b64="INVALID!!!"),
    ]
    for bad_creds in bad_totp_creds:
        with pytest.raises(ValueError):
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="summer",
                publishedfileid=3123456789,
                auth_mode="totp",
                credentials=bad_creds,
                runner=_never_called_runner,
            )

    for bad_id in (0, -42):
        with pytest.raises(ValueError):
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="summer",
                publishedfileid=bad_id,
                auth_mode="totp",
                credentials=SteamCmdCredentials(
                    username="user",
                    password="pw",
                    shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
                ),
                runner=_never_called_runner,
            )

    assert runner_invoked is False


def test_steamcmd_scrubs_adjacent_secrets_connectcache_login_and_hex_tokens_and_allowlists_diagnostics() -> (  # noqa: E501
    None
):
    """Scrub adjacent/overlapping secrets, ConnectCache, login lines, >=32 hex, and allowlist."""
    short_secret = "AlphaSecret"
    long_secret = "AlphaSecret_ExtendedSuffix99"
    totp_code = "PV9M4"
    hex_token_32 = "0123456789abcdef0123456789abcdef"
    hex_token_40 = "ABCDEF0123456789abcdef0123456789deadbeef"
    connect_tok = "eyJhbGciOiJSUzI1NiJ9.SuperSensitiveTokenValue"

    raw_output = (
        f"Steam> login myuser {long_secret} {totp_code}\n"
        f"Preparing update...{long_secret}{short_secret}{totp_code}Success.\n"
        f'"ConnectCache"\n{{\n\t"76561198446171414"\t\t"{connect_tok}"\n}}\n'
        f"Session={hex_token_32} Digest:{hex_token_40} PublishedFileID: 3123456789\n"
        "Uploading content...\n"
        "Unrelated internal debug trace should be dropped by allowlist\n"
        "Committing update...Success.\n"
    )

    scrubbed = scrub_steamcmd_output(
        raw_output,
        secrets=[short_secret, long_secret, "myuser", totp_code],
    )

    for forbidden in (
        short_secret,
        long_secret,
        "ExtendedSuffix99",
        "myuser",
        totp_code,
        hex_token_32,
        hex_token_40,
        connect_tok,
    ):
        assert forbidden not in scrubbed
    # 10-digit publishedfileid and stage text survive scrubbing intact
    assert "3123456789" in scrubbed
    assert "Committing update...Success." in scrubbed

    diagnostics = extract_allowlisted_diagnostics(scrubbed)
    assert any("Uploading content" in line for line in diagnostics)
    assert any("Committing update...Success." in line for line in diagnostics)
    assert any("3123456789" in line for line in diagnostics)
    assert not any("Unrelated internal debug trace" in line for line in diagnostics)
    assert not any("ConnectCache" in line for line in diagnostics)

    # Cap at MAX_DIAGNOSTIC_LINES
    many_lines = "\n".join(f"Uploading content chunk {i}" for i in range(MAX_DIAGNOSTIC_LINES + 25))
    capped = extract_allowlisted_diagnostics(many_lines)
    assert len(capped) == MAX_DIAGNOSTIC_LINES


def test_steamcmd_accepts_single_line_committing_update_success_and_rejects_empty_or_error_output(
    tmp_path: Path,
) -> None:
    """Accept single-line Committing update...Success.; reject empty or ERROR!/FAILED ( output."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    creds = SteamCmdCredentials(
        username="proof_user",
        password="ProofPassword!1",
        shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
    )

    def _make_runner(stdout: str, stderr: str = "", returncode: int = 0):
        def _runner(
            args: Sequence[str],
            *,
            capture_output: bool = True,
            text: bool = True,
            encoding: str | None = "utf-8",
            errors: str | None = "replace",
            timeout: float | None = None,
            env: Mapping[str, str] | None = None,
            check: bool = False,
        ) -> subprocess.CompletedProcess[str]:
            _ = (capture_output, text, encoding, errors, timeout, env, check)
            argv = list(args)
            if argv == [str(fake_steamcmd), "+quit"]:
                return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
            return subprocess.CompletedProcess(
                args=argv, returncode=returncode, stdout=stdout, stderr=stderr
            )

        return _runner

    # Single-line Committing update...Success. + non-command-echo publishedfileid -> ok=True
    receipt_ok = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=creds,
        temp_root=tmp_path / "rt_ok",
        min_totp_remaining_seconds=0.0,
        runner=_make_runner(
            "Preparing update...\n"
            "Uploading content...\n"
            "Updating Workshop item 3123456789...\n"
            "Committing update...Success.\n"
        ),
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )
    assert receipt_ok.ok is True
    assert receipt_ok.success_confirmed is True
    assert receipt_ok.publishedfileid_confirmed is True
    assert receipt_ok.vdf_publishedfileid_matched is True
    assert receipt_ok.error_summary is None

    # Empty stdout/stderr with exit_code == 0 -> ok=False
    receipt_empty = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=creds,
        temp_root=tmp_path / "rt_empty",
        min_totp_remaining_seconds=0.0,
        runner=_make_runner("", ""),
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )
    assert receipt_empty.ok is False
    assert receipt_empty.exit_code == 0
    assert receipt_empty.success_confirmed is False
    assert receipt_empty.publishedfileid_confirmed is False

    # exit_code == 0 with Success. alongside ERROR! or FAILED ( -> ok=False
    for bad_stdout in (
        "PublishedFileID: 3123456789\nSuccess.\nERROR! Failed to update workshop item\n",
        "PublishedFileID: 3123456789\nCommitting update...Success.\nFAILED (Limit Exceeded)\n",
    ):
        receipt_err = run_steamcmd_publish(
            steamcmd_executable=fake_steamcmd,
            vdf_path=vdf_path,
            edition="summer",
            publishedfileid=3123456789,
            auth_mode="totp",
            credentials=creds,
            temp_root=tmp_path / "rt_err",
            min_totp_remaining_seconds=0.0,
            runner=_make_runner(bad_stdout),
            clock=lambda: 59.0,
            sleeper=lambda _: None,
        )
        assert receipt_err.ok is False
        assert receipt_err.success_confirmed is False


def test_steamcmd_rejects_command_echo_only_publishedfileid_and_post_run_vdf_mismatch(
    tmp_path: Path,
) -> None:
    """Reject command-echo-only publishedfileid matches and post-run VDF ID drift."""
    content_dir = tmp_path / "content_echo"
    content_dir.mkdir()
    vdf_path = tmp_path / "vdf_echo" / "3123456789.vdf"
    spec = WorkshopUpdateVdfSpec(
        appid=ETS2_APP_ID,
        publishedfileid=3123456789,
        contentfolder=content_dir,
        changenote="Weekly automated update",
    )
    vdf_module.write_update_vdf(spec, vdf_path)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    creds = SteamCmdCredentials(
        username="echo_user",
        password="EchoPassword!1",
        shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
    )

    # Case 1: publishedfileid appears ONLY on echoed workshop_build_item command line
    echo_only_stdout = (
        f'Steam> workshop_build_item "{vdf_path.resolve()}"\n'
        "Preparing update...\n"
        "Committing update...Success.\n"
    )
    success_c, id_c, auth_err, err_sum = evaluate_steamcmd_output(
        echo_only_stdout,
        "",
        exit_code=0,
        expected_publishedfileid=3123456789,
    )
    assert success_c is True
    assert id_c is False
    assert auth_err is None
    assert err_sum is not None

    def _echo_only_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv, returncode=0, stdout=echo_only_stdout, stderr=""
        )

    receipt_echo = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=creds,
        temp_root=tmp_path / "rt_echo",
        min_totp_remaining_seconds=0.0,
        runner=_echo_only_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )
    assert receipt_echo.ok is False
    assert receipt_echo.publishedfileid_confirmed is False

    # Case 2: Simulated SteamCMD rewrites VDF publishedfileid to a mismatched ID
    def _vdf_mutating_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        mutated = vdf_path.read_text("utf-8").replace("3123456789", "9999999999")
        vdf_path.write_text(mutated, encoding="utf-8")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    receipt_mismatch = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=creds,
        temp_root=tmp_path / "rt_mismatch",
        min_totp_remaining_seconds=0.0,
        runner=_vdf_mutating_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )
    assert receipt_mismatch.ok is False
    assert receipt_mismatch.vdf_publishedfileid_matched is False
    assert receipt_mismatch.error_summary is not None


def test_steamcmd_bootstrap_failure_aborts_before_totp_or_upload(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Non-zero bootstrap +quit aborts immediately without minting TOTP or running upload."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    calls: list[list[str]] = []
    dynamic_secrets: list[str] = []

    def _forbid_totp(*args: object, **kwargs: object) -> object:
        _ = (args, kwargs)
        raise AssertionError("mint_steam_totp must not run when bootstrap fails")

    monkeypatch.setattr(steamcmd_module, "mint_steam_totp", _forbid_totp)

    def _failing_bootstrap_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        calls.append(argv)
        return subprocess.CompletedProcess(
            args=argv,
            returncode=7,
            stdout="Steam Console Client\nERROR! Failed to self-update\n",
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="boot_user",
            password="BootPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=tmp_path / "rt_boot_fail",
        on_dynamic_secret=dynamic_secrets.append,
        runner=_failing_bootstrap_runner,
    )

    assert len(calls) == 1
    assert calls[0] == [str(fake_steamcmd), "+quit"]
    assert dynamic_secrets == []
    assert receipt.ok is False
    assert receipt.bootstrap_exit_code == 7
    assert receipt.exit_code == 7
    assert receipt.success_confirmed is False
    assert receipt.error_summary is not None


@pytest.mark.parametrize(
    ("steam_message", "expected_reason"),
    [
        (
            "Logging in user 'bot' to Steam Public...FAILED (Invalid Login Auth Code)",
            "invalid_auth_code",
        ),
        ("Logging in user 'bot' to Steam Public...FAILED (Access Denied)", "access_denied"),
        (
            "Logging in user 'bot' to Steam Public...FAILED (Rate Limit Exceeded)",
            "rate_limit_exceeded",
        ),
        ("Cached credentials not found for user 'bot'", "cached_credentials_missing"),
    ],
)
def test_steamcmd_auth_failures_never_retry_and_classify_reason(
    tmp_path: Path,
    steam_message: str,
    expected_reason: str,
) -> None:
    """Auth failures run strictly once (zero retry loops) and classify canonical reason."""
    assert classify_auth_failure(steam_message) == expected_reason

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    invocations: list[list[str]] = []

    def _auth_fail_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        invocations.append(argv)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv, returncode=5, stdout=f"{steam_message}\n", stderr=""
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="winter",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="bot",
            password="AuthPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=tmp_path / f"rt_{expected_reason}",
        min_totp_remaining_seconds=0.0,
        runner=_auth_fail_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )

    assert len(invocations) == 2
    assert invocations[0] == [str(fake_steamcmd), "+quit"]
    assert invocations[1][1] == "+runscript"
    assert receipt.ok is False
    assert receipt.auth_failure_reason == expected_reason
    assert receipt.success_confirmed is False


def test_steamcmd_totp_boundary_wait_occurs_after_bootstrap_and_receipt_json_roundtrips(
    tmp_path: Path,
) -> None:
    """Wait across <5s TOTP boundary AFTER +quit bootstrap and round-trip receipt JSON."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    events: list[str] = []
    ticks = iter([27.0, 30.25])

    def _sleeper(seconds: float) -> None:
        events.append(f"sleep:{seconds:.2f}")

    def _runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            events.append("bootstrap:+quit")
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        events.append("upload:+runscript")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    sha = "a" * 64
    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="wait_user",
            password="WaitPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        layout="zip",
        temp_root=tmp_path / "rt_wait",
        payload_sha256=sha,
        package_version="1.62-2026.51",
        on_dynamic_secret=lambda code: events.append(f"dynamic_secret:{code}"),
        runner=_runner,
        clock=lambda: next(ticks),
        sleeper=_sleeper,
    )

    assert events == ["bootstrap:+quit", "sleep:3.25", "dynamic_secret:PV9M4", "upload:+runscript"]
    assert receipt.ok is True
    assert receipt.payload_sha256 == sha
    assert receipt.package_version == "1.62-2026.51"

    receipt_path = tmp_path / "receipts" / "summer_receipt.json"
    written = write_publish_receipt(receipt, receipt_path)
    assert not written.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in written
    assert written.endswith(b"\n")
    assert receipt_path.read_bytes() == written

    loaded = load_publish_receipt(receipt_path)
    assert loaded == receipt

    # Reject UTF-8 BOM and CRLF in load_publish_receipt
    bom_path = tmp_path / "receipts" / "bom.json"
    bom_path.write_bytes(b"\xef\xbb\xbf" + written)
    with pytest.raises(ValueError, match="BOM"):
        load_publish_receipt(bom_path)

    crlf_path = tmp_path / "receipts" / "crlf.json"
    crlf_path.write_bytes(written.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="LF"):
        load_publish_receipt(crlf_path)


def test_publish_steamcmd_has_no_print_logging_or_cyclic_imports() -> None:
    """Enforce zero print()/logging, AST DAG isolation, no cyclic imports, and sorted __all__."""
    assert steamcmd_module.__all__ == sorted(steamcmd_module.__all__)

    rel_path = Path("src/ets2_realism/publish/steamcmd.py")
    source = (REPO_ROOT / rel_path).read_text("utf-8")
    tree = ast.parse(source, filename=str(rel_path))

    forbidden_roots = {"logging", "httpx", "openpyxl"}
    forbidden_subpackages = {"fetch", "merge", "audit", "cli"}
    forbidden_publish_siblings = {
        "ets2_realism.publish.ledger",
        "ets2_realism.publish.release",
        "ets2_realism.publish.gate",
        "ets2_realism.publish.workflow_summary",
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                assert root not in forbidden_roots, f"Forbidden import {alias.name}"
                assert alias.name not in forbidden_publish_siblings, f"Cyclic import {alias.name}"
                if alias.name.startswith("ets2_realism."):
                    subpkg = alias.name.split(".")[1]
                    assert subpkg not in forbidden_subpackages, f"DAG breach: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            root = node.module.split(".", 1)[0]
            assert root not in forbidden_roots, f"Forbidden import from {node.module}"
            assert node.module not in forbidden_publish_siblings, f"Cyclic import {node.module}"
            if node.module.startswith("ets2_realism."):
                subpkg = node.module.split(".")[1]
                assert subpkg not in forbidden_subpackages, f"DAG breach: {node.module}"
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            pytest.fail(f"Domain module {rel_path} must not call print()")


# ---------------------------------------------------------------------------
# Plan 13-05 (Wave 4): CLI publish steamcmd-prep and publish steamcmd-run
# ---------------------------------------------------------------------------


def _write_minimal_update_vdf(vdf_path: Path, content_dir: Path, publishedfileid: int) -> None:
    content_dir.mkdir(parents=True, exist_ok=True)
    vdf_path.parent.mkdir(parents=True, exist_ok=True)
    vdf_path.write_text(
        '"workshopitem"\n'
        "{\n"
        '\t"appid"\t\t"227300"\n'
        f'\t"publishedfileid"\t\t"{publishedfileid}"\n'
        f'\t"contentfolder"\t\t"{content_dir.resolve().as_posix()}"\n'
        '\t"changenote"\t\t"Update"\n'
        "}\n",
        encoding="utf-8",
        newline="\n",
    )


def test_cli_publish_steamcmd_prep_dir_and_zip_and_error_exits(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify publish steamcmd-prep supports dir/zip layouts and rejects invalid inputs."""
    import json

    from ets2_realism.cli import main

    source_workshop = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_summer",
    )

    # 1. --layout dir (default) with --json and --out
    staging_dir = tmp_path / "staged_dir"
    vdf_dir = tmp_path / "vdf_dir" / "workshop.vdf"
    prep_json = tmp_path / "prep_dir.json"
    rc_dir = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(staging_dir),
            "--vdf-out",
            str(vdf_dir),
            "--changelog",
            str(REPO_ROOT / "CHANGELOG_SUMMER.md"),
            "--layout",
            "dir",
            "--baseline-dir",
            str(BASELINE_DIR),
            "--json",
            "--out",
            str(prep_json),
        ]
    )
    cap_dir = capsys.readouterr()
    assert rc_dir == 0
    assert cap_dir.out == ""
    assert cap_dir.err == ""
    assert vdf_dir.is_file()
    assert not vdf_dir.resolve().is_relative_to(staging_dir.resolve())

    prep_bytes = prep_json.read_bytes()
    assert not prep_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in prep_bytes
    assert prep_bytes.endswith(b"\n")
    prep_data = json.loads(prep_bytes.decode("utf-8"))
    assert prep_data["edition"] == "summer"
    assert prep_data["layout"] == "dir"
    assert prep_data["publishedfileid"] == 3123456789
    assert prep_data["changenote_truncated"] is True
    assert 1 <= prep_data["changenote_bytes"] <= MAX_CHANGENOTE_UTF8_BYTES
    assert prep_data["validation_ok"] is True

    # 2. --layout zip stages versions.sii + universal.zip (2 files)
    staging_zip = tmp_path / "staged_zip"
    vdf_zip = tmp_path / "vdf_zip" / "workshop.vdf"
    rc_zip = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(staging_zip),
            "--vdf-out",
            str(vdf_zip),
            "--changelog",
            str(REPO_ROOT / "CHANGELOG_SUMMER.md"),
            "--layout",
            "zip",
            "--baseline-dir",
            str(BASELINE_DIR),
            "--json",
        ]
    )
    cap_zip = capsys.readouterr()
    assert rc_zip == 0
    assert cap_zip.err == ""
    zip_data = json.loads(cap_zip.out)
    assert zip_data["layout"] == "zip"
    assert zip_data["staged_file_count"] == 2
    assert isinstance(zip_data["universal_zip_sha256"], str)
    assert len(zip_data["universal_zip_sha256"]) == 64
    assert sorted(p.name for p in staging_zip.iterdir()) == ["universal.zip", "versions.sii"]

    # 3. Error exits: publishedfileid=0, VDF inside staging_dir, missing changelog, BOM changelog
    bad_vdf_zero = tmp_path / "bad_zero.vdf"
    rc_zero = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "0",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(tmp_path / "stage_zero"),
            "--vdf-out",
            str(bad_vdf_zero),
            "--changelog",
            str(REPO_ROOT / "CHANGELOG_SUMMER.md"),
        ]
    )
    cap_zero = capsys.readouterr()
    assert rc_zero == 1
    assert "error:" in cap_zero.err
    assert not bad_vdf_zero.exists()

    inside_stage = tmp_path / "stage_inside"
    inside_vdf = inside_stage / "workshop.vdf"
    rc_inside = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(inside_stage),
            "--vdf-out",
            str(inside_vdf),
            "--changelog",
            str(REPO_ROOT / "CHANGELOG_SUMMER.md"),
        ]
    )
    cap_inside = capsys.readouterr()
    assert rc_inside == 1
    assert "error:" in cap_inside.err
    assert not inside_vdf.exists()

    missing_vdf = tmp_path / "missing_cl.vdf"
    rc_missing = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(tmp_path / "stage_missing"),
            "--vdf-out",
            str(missing_vdf),
            "--changelog",
            str(tmp_path / "nonexistent.md"),
        ]
    )
    cap_missing = capsys.readouterr()
    assert rc_missing == 1
    assert "error:" in cap_missing.err
    assert not missing_vdf.exists()

    bom_cl = tmp_path / "bom_changelog.md"
    bom_cl.write_bytes(b"\xef\xbb\xbf# Release\n\n- Updated prices.\n")
    bom_vdf = tmp_path / "bom_cl.vdf"
    rc_bom = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_workshop),
            "--staging-dir",
            str(tmp_path / "stage_bom"),
            "--vdf-out",
            str(bom_vdf),
            "--changelog",
            str(bom_cl),
        ]
    )
    cap_bom = capsys.readouterr()
    assert rc_bom == 1
    assert "error:" in cap_bom.err
    assert not bom_vdf.exists()


def test_cli_publish_steamcmd_run_forbids_credential_argv_flags_and_rejects_missing_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Ensure publish steamcmd-run defines zero secret argv flags and fails fast on missing env."""
    import argparse
    from typing import cast

    from ets2_realism.cli import build_parser, main

    parser = build_parser()
    # Navigate to publish -> steamcmd-run subparser
    publish_parser: argparse.ArgumentParser | None = None
    for action in getattr(parser, "_actions", ()):
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict) and "publish" in choices:
            publish_parser = cast(argparse.ArgumentParser, choices["publish"])
            break
    assert publish_parser is not None

    run_parser: argparse.ArgumentParser | None = None
    for action in getattr(publish_parser, "_actions", ()):
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict) and "steamcmd-run" in choices:
            run_parser = cast(argparse.ArgumentParser, choices["steamcmd-run"])
            break
    assert run_parser is not None, "publish steamcmd-run subparser is not registered"

    option_strings: set[str] = set()
    for action in getattr(run_parser, "_actions", ()):
        for opt in getattr(action, "option_strings", ()):
            option_strings.add(str(opt))

    forbidden_flags = {
        "--password",
        "--shared-secret",
        "--config-vdf",
        "--secret",
        "--token",
        "--username",
    }
    assert option_strings.isdisjoint(forbidden_flags), (
        f"Credential flags must never exist on steamcmd-run: {option_strings & forbidden_flags}"
    )

    vdf_path = tmp_path / "workshop.vdf"
    _write_minimal_update_vdf(vdf_path, tmp_path / "content", 3123456789)
    fake_bin = tmp_path / "steamcmd"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")

    subprocess_called = False

    def _forbid_subprocess(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal subprocess_called
        subprocess_called = True
        raise AssertionError("subprocess.run must not be called when required env vars are missing")

    monkeypatch.setattr(subprocess, "run", _forbid_subprocess)

    for env_key in ("STEAM_USERNAME", "STEAM_PASSWORD", "STEAM_SHARED_SECRET", "STEAM_CONFIG_VDF"):
        monkeypatch.delenv(env_key, raising=False)

    base_argv = [
        "publish",
        "steamcmd-run",
        "--steamcmd",
        str(fake_bin),
        "--vdf",
        str(vdf_path),
        "--edition",
        "summer",
        "--publishedfileid",
        "3123456789",
        "--receipt-out",
        str(tmp_path / "receipt.json"),
    ]

    # Missing STEAM_USERNAME
    rc = main([*base_argv, "--auth-mode", "totp"])
    cap = capsys.readouterr()
    assert rc == 1
    assert "STEAM_USERNAME" in cap.err
    assert subprocess_called is False

    # Missing STEAM_PASSWORD (totp)
    monkeypatch.setenv("STEAM_USERNAME", "pub_bot")
    rc = main([*base_argv, "--auth-mode", "totp"])
    cap = capsys.readouterr()
    assert rc == 1
    assert "STEAM_PASSWORD" in cap.err
    assert "pub_bot" not in cap.err
    assert subprocess_called is False

    # Missing STEAM_SHARED_SECRET (totp)
    monkeypatch.setenv("STEAM_PASSWORD", "SuperSecretPass!42")
    rc = main([*base_argv, "--auth-mode", "totp"])
    cap = capsys.readouterr()
    assert rc == 1
    assert "STEAM_SHARED_SECRET" in cap.err
    assert "SuperSecretPass!42" not in cap.err
    assert subprocess_called is False

    # Missing STEAM_CONFIG_VDF (config_vdf)
    rc = main([*base_argv, "--auth-mode", "config_vdf"])
    cap = capsys.readouterr()
    assert rc == 1
    assert "STEAM_CONFIG_VDF" in cap.err
    assert subprocess_called is False


def test_cli_publish_steamcmd_run_totp_masks_dynamic_code_in_github_actions_and_writes_receipt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Under GITHUB_ACTIONS=true, publish steamcmd-run emits ::add-mask::PV9M4 & writes receipt."""
    import time

    from ets2_realism.cli import main

    vdf_path = tmp_path / "workshop.vdf"
    _write_minimal_update_vdf(vdf_path, tmp_path / "content", 3123456789)
    fake_bin = tmp_path / "steamcmd"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    receipt_out = tmp_path / "receipts" / "summer.json"

    secret_user = "gh_actions_publisher"
    secret_pass = "UltraSecretPass!999"
    secret_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("STEAM_USERNAME", secret_user)
    monkeypatch.setenv("STEAM_PASSWORD", secret_pass)
    monkeypatch.setenv("STEAM_SHARED_SECRET", secret_b64)
    monkeypatch.delenv("STEAM_CONFIG_VDF", raising=False)

    def _noop_sleep(_seconds: float) -> None:
        return None

    monkeypatch.setattr(time, "time", lambda: 59.0)
    monkeypatch.setattr(time, "sleep", _noop_sleep)

    def _fake_run(
        args: Sequence[str],
        **_kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        if "+quit" in args:
            return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=0,
            stdout=(
                f"Logging in user {secret_user} with {secret_pass} PV9M4\n"
                "PublishedFileID: 3123456789\n"
                "Committing update...Success.\n"
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", _fake_run)

    sha = "a" * 64
    rc = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "totp",
            "--layout",
            "dir",
            "--receipt-out",
            str(receipt_out),
            "--temp-root",
            str(tmp_path / "temp_root"),
            "--payload-sha256",
            sha,
            "--package-version",
            "1.62-2026.50",
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0
    assert cap.err == ""
    assert "::add-mask::PV9M4\n" in cap.out
    assert secret_user not in cap.out
    assert secret_pass not in cap.out
    assert secret_b64 not in cap.out

    assert receipt_out.is_file()
    raw_receipt_text = receipt_out.read_text("utf-8")
    assert secret_user not in raw_receipt_text
    assert secret_pass not in raw_receipt_text
    assert secret_b64 not in raw_receipt_text
    assert "PV9M4" not in raw_receipt_text

    loaded = load_publish_receipt(receipt_out)
    assert loaded.ok is True
    assert loaded.edition == "summer"
    assert loaded.auth_mode == "totp"
    assert loaded.layout == "dir"
    assert loaded.publishedfileid == 3123456789
    assert loaded.payload_sha256 == sha
    assert loaded.package_version == "1.62-2026.50"


def test_cli_publish_steamcmd_run_local_json_and_config_vdf_and_failure_receipt_exit_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify local --json omits ::add-mask::, config_vdf works, and failures persist receipt."""
    import json
    import time

    from ets2_realism.cli import main

    vdf_path = tmp_path / "workshop.vdf"
    _write_minimal_update_vdf(vdf_path, tmp_path / "content", 3123456789)
    fake_bin = tmp_path / "steamcmd"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")

    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("STEAM_USERNAME", "local_pub")
    monkeypatch.setenv("STEAM_PASSWORD", "LocalPass!77")
    monkeypatch.setenv("STEAM_SHARED_SECRET", "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=")
    monkeypatch.delenv("STEAM_CONFIG_VDF", raising=False)
    monkeypatch.setattr(time, "time", lambda: 35.0)

    def _ok_run(
        args: Sequence[str],
        **_kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        if "+quit" in args:
            return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", _ok_run)

    # 1. Local mode --json emits pure JSON with zero ::add-mask::
    local_receipt = tmp_path / "local_receipt.json"
    rc_local = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "totp",
            "--layout",
            "dir",
            "--receipt-out",
            str(local_receipt),
            "--temp-root",
            str(tmp_path / "tmp_local"),
            "--json",
        ]
    )
    cap_local = capsys.readouterr()
    assert rc_local == 0
    assert cap_local.err == ""
    assert "::add-mask::" not in cap_local.out
    parsed_local = json.loads(cap_local.out)
    assert parsed_local["ok"] is True
    assert load_publish_receipt(local_receipt).ok is True

    # 2. config_vdf mode with STEAM_USERNAME + STEAM_CONFIG_VDF only
    cfg_vdf_text = '"InstallConfigStore"\n{\n\t"ConnectCache"\n\t{\n\t\t"123" "deadbeef"\n\t}\n}\n'
    monkeypatch.delenv("STEAM_PASSWORD", raising=False)
    monkeypatch.delenv("STEAM_SHARED_SECRET", raising=False)
    monkeypatch.setenv("STEAM_CONFIG_VDF", base64.b64encode(cfg_vdf_text.encode("utf-8")).decode())

    cfg_receipt = tmp_path / "cfg_receipt.json"
    rc_cfg = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "winter",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "config_vdf",
            "--layout",
            "zip",
            "--receipt-out",
            str(cfg_receipt),
            "--temp-root",
            str(tmp_path / "tmp_cfg"),
            "--json",
        ]
    )
    cap_cfg = capsys.readouterr()
    assert rc_cfg == 0
    assert cap_cfg.err == ""
    loaded_cfg = load_publish_receipt(cfg_receipt)
    assert loaded_cfg.ok is True
    assert loaded_cfg.auth_mode == "config_vdf"
    assert loaded_cfg.layout == "zip"

    # 3. Upload failure STILL writes sanitized receipt JSON and returns exit code 1
    def _fail_run(
        args: Sequence[str],
        **_kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        if "+quit" in args:
            return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=5,
            stdout="FAILED (Invalid Login Auth Code)\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", _fail_run)
    fail_receipt = tmp_path / "fail_receipt.json"
    rc_fail = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "config_vdf",
            "--receipt-out",
            str(fail_receipt),
            "--temp-root",
            str(tmp_path / "tmp_fail"),
        ]
    )
    cap_fail = capsys.readouterr()
    assert rc_fail == 1
    assert fail_receipt.is_file()
    loaded_fail = load_publish_receipt(fail_receipt)
    assert loaded_fail.ok is False
    assert loaded_fail.exit_code == 5
    assert loaded_fail.auth_failure_reason == "invalid_auth_code"
    assert "deadbeef" not in fail_receipt.read_text("utf-8")
    assert "deadbeef" not in cap_fail.out
    assert "deadbeef" not in cap_fail.err


# ---------------------------------------------------------------------------
# Phase 13 Code Review Fixes (WR-01 .. WR-06)
# ---------------------------------------------------------------------------


def test_wr01_steamcmd_prep_resolves_bundled_162_baseline_when_baseline_dir_omitted(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """WR-01: Omitting baseline_dir still enforces bundled 1.62 core realism invariants."""
    from ets2_realism.cli import main
    from ets2_realism.validate.workshop import validate_workshop_package

    mutated_src = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "mutated_baseline_violation",
    )
    germany_sui = mutated_src / "universal" / "def" / "country" / "germany.sui"
    original_text = germany_sui.read_text("utf-8")
    mutated_text, count = re.subn(
        r"(^\s*country_id:\s*)\d+",
        r"\g<1>999",
        original_text,
        count=1,
        flags=re.MULTILINE,
    )
    assert count == 1
    germany_sui.write_text(mutated_text, encoding="utf-8", newline="\n")

    # Confirm the mutation is syntactically valid and only caught when 1.62 baseline is loaded.
    no_baseline_report = validate_workshop_package(
        mutated_src,
        baseline_dir=None,
        profile="core",
    )
    assert no_baseline_report.ok is True

    # 1. Domain API prepare_steamcmd_upload(..., baseline_dir=None) rejects in both dir & zip.
    for layout in ("dir", "zip"):
        vdf_out = tmp_path / f"vdf_wr01_{layout}" / "workshop.vdf"
        with pytest.raises(ValueError, match="ETS2R-INV-IDENTITY"):
            prepare_steamcmd_upload(
                edition="summer",
                publishedfileid=3123456789,
                source_workshop_dir=mutated_src,
                staging_dir=tmp_path / f"stage_wr01_{layout}",
                vdf_path=vdf_out,
                changenote_markdown="# Update\n- Fuel price update\n",
                layout=layout,
                baseline_dir=None,
            )
        assert not vdf_out.exists()

    # 2. CLI publish steamcmd-prep omitting --baseline-dir rejects with exit code 1.
    cli_vdf_out = tmp_path / "vdf_wr01_cli" / "workshop.vdf"
    rc = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(mutated_src),
            "--staging-dir",
            str(tmp_path / "stage_wr01_cli"),
            "--vdf-out",
            str(cli_vdf_out),
            "--changelog",
            str(REPO_ROOT / "CHANGELOG_SUMMER.md"),
            "--layout",
            "zip",
        ]
    )
    cap = capsys.readouterr()
    assert rc == 1
    assert "ETS2R-INV-IDENTITY" in cap.err
    assert not cli_vdf_out.exists()


def test_wr02_scrub_steamcmd_output_redacts_case_insensitive_usernames_and_user_status_lines(
    tmp_path: Path,
) -> None:
    """WR-02: Mixed-case STEAM_USERNAME lowercased by SteamCMD never leaks into receipts/summary."""
    from ets2_realism.publish.workflow_summary import render_publish_receipt_step_summary_markdown

    # 1. Direct regex scrubbing of quoted user-status lines even without explicit username secret
    direct_status = (
        "Logging in user 'ets2pubbot' to Steam Public...OK\n"
        'Cached credentials not found for user "OtherBotAccount"\n'
    )
    direct_scrubbed = scrub_steamcmd_output(direct_status)
    assert "ets2pubbot" not in direct_scrubbed.lower()
    assert "otherbotaccount" not in direct_scrubbed.lower()
    assert f"Logging in user '{REDACTED_TOKEN}' to Steam Public...OK" in direct_scrubbed
    assert f'Cached credentials not found for user "{REDACTED_TOKEN}"' in direct_scrubbed

    # 2. Case-insensitive secret scrubbing + longest-first exact secret precedence
    mixed_scrubbed = scrub_steamcmd_output(
        "Password Ets2PubBot_Pass99 for ets2pubbot and ETS2PUBBOT",
        secrets=["Ets2PubBot", "Ets2PubBot_Pass99"],
        case_insensitive_secrets=["Ets2PubBot"],
    )
    assert "ets2pubbot" not in mixed_scrubbed.lower()
    assert "Pass99" not in mixed_scrubbed
    assert mixed_scrubbed == f"Password {REDACTED_TOKEN} for {REDACTED_TOKEN} and {REDACTED_TOKEN}"

    # 3. Full run_steamcmd_publish with mixed-case username lowercased in SteamCMD output
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    def _mixed_case_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout=(
                "Logging in user 'ets2pubbot' to Steam Public...OK\n"
                "Uploading content for ETS2PUBBOT...\n"
                "PublishedFileID: 3123456789\n"
                "Committing update...Success.\n"
            ),
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="Ets2PubBot",
            password="Ets2PubBot_Secret!99",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=tmp_path / "rt_wr02",
        min_totp_remaining_seconds=0.0,
        runner=_mixed_case_runner,
        clock=lambda: 59.0,
        sleeper=lambda _: None,
    )

    assert receipt.ok is True
    assert any(f"Logging in user '{REDACTED_TOKEN}'" in line for line in receipt.diagnostics)
    serialized = serialize_receipt_bytes(receipt).decode("utf-8")
    summary_md = render_publish_receipt_step_summary_markdown(receipt)
    for rendered in ("\n".join(receipt.diagnostics), serialized, summary_md):
        assert "ets2pubbot" not in rendered.lower()
        assert "secret!99" not in rendered.lower()


def test_wr03_cli_publish_steamcmd_run_rejects_json_with_github_actions_in_totp_mode(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """WR-03: Reject --json under GITHUB_ACTIONS=true in totp mode; allow config_vdf."""
    import json

    from ets2_realism.cli import main

    vdf_path = tmp_path / "workshop.vdf"
    _write_minimal_update_vdf(vdf_path, tmp_path / "content", 3123456789)
    fake_bin = tmp_path / "steamcmd"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("STEAM_USERNAME", "gh_bot")
    monkeypatch.setenv("STEAM_PASSWORD", "GhSecretPass!1")
    monkeypatch.setenv("STEAM_SHARED_SECRET", "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=")

    subprocess_called = False

    def _forbid_run(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        nonlocal subprocess_called
        subprocess_called = True
        raise AssertionError("subprocess.run must not be called when --json + GITHUB_ACTIONS totp")

    monkeypatch.setattr(subprocess, "run", _forbid_run)

    totp_receipt = tmp_path / "totp_receipt.json"
    rc_totp = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "totp",
            "--receipt-out",
            str(totp_receipt),
            "--json",
        ]
    )
    cap_totp = capsys.readouterr()
    assert rc_totp == 1
    assert cap_totp.out == ""
    assert "--receipt-out" in cap_totp.err
    assert "::add-mask::" in cap_totp.err
    assert subprocess_called is False
    assert not totp_receipt.exists()

    # config_vdf mode emits no ::add-mask:: codes and still allows --json under GITHUB_ACTIONS=true
    cfg_vdf_text = '"InstallConfigStore"\n{\n\t"ConnectCache"\n\t{\n\t\t"123" "deadbeef"\n\t}\n}\n'
    monkeypatch.setenv("STEAM_CONFIG_VDF", base64.b64encode(cfg_vdf_text.encode("utf-8")).decode())

    def _ok_run(
        args: Sequence[str],
        **_kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        if "+quit" in args:
            return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", _ok_run)
    cfg_receipt = tmp_path / "cfg_receipt.json"
    rc_cfg = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_bin),
            "--vdf",
            str(vdf_path),
            "--edition",
            "winter",
            "--publishedfileid",
            "3123456789",
            "--auth-mode",
            "config_vdf",
            "--receipt-out",
            str(cfg_receipt),
            "--temp-root",
            str(tmp_path / "tmp_cfg_gh"),
            "--json",
        ]
    )
    cap_cfg = capsys.readouterr()
    assert rc_cfg == 0
    assert cap_cfg.err == ""
    assert "::add-mask::" not in cap_cfg.out
    parsed_cfg = json.loads(cap_cfg.out)
    assert parsed_cfg["ok"] is True
    assert parsed_cfg["auth_mode"] == "config_vdf"


@pytest.mark.parametrize(
    "bad_override",
    [
        {"bootstrap_exit_code": 1},
        {"exit_code": 5},
        {"success_confirmed": False},
        {"publishedfileid_confirmed": False},
        {"vdf_publishedfileid_matched": False},
        {"auth_failure_reason": "invalid_auth_code"},
    ],
)
def test_wr04_receipt_rejects_inconsistent_ok_true_on_model_load_and_finalize_ledger(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    bad_override: dict[str, object],
) -> None:
    """WR-04: SteamCmdPublishReceipt rejects ok=True when any proof invariant is violated."""
    import json

    from ets2_realism.cli import main
    from ets2_realism.publish import (
        PublishedLedger,
        SteamCmdPublishReceipt,
        write_published_ledger,
    )

    payload: dict[str, object] = {
        "schema_version": 1,
        "edition": "summer",
        "auth_mode": "totp",
        "layout": "dir",
        "publishedfileid": 3123456789,
        "ok": True,
        "exit_code": 0,
        "bootstrap_exit_code": 0,
        "success_confirmed": True,
        "publishedfileid_confirmed": True,
        "vdf_publishedfileid_matched": True,
        "auth_failure_reason": None,
        "error_summary": None,
        "payload_sha256": "a" * 64,
        "package_version": "1.62-2026.51",
        "diagnostics": [],
    }
    payload.update(bad_override)

    # 1. Direct Pydantic validation fails
    with pytest.raises(ValidationError, match="ok=True"):
        SteamCmdPublishReceipt.model_validate(payload)

    # 2. On-disk JSON load_publish_receipt fails
    forged_receipt_path = tmp_path / "forged_receipt.json"
    forged_receipt_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(ValidationError, match="ok=True"):
        load_publish_receipt(forged_receipt_path)

    # 3. CLI publish finalize-ledger refuses forged receipt and leaves state/published.json intact
    state_path = tmp_path / "state" / "published.json"
    initial_state_bytes = write_published_ledger(PublishedLedger(), state_path)
    release_summary_path = tmp_path / "release_summary.json"
    release_summary_path.write_text(
        json.dumps(
            {
                "build_date": "2026-12-20",
                "force_run": False,
                "any_changed": True,
                "snapshots_changed": True,
                "summer_changed": True,
                "winter_changed": False,
                "changed_editions": ["summer"],
                "editions": {
                    "summer": {
                        "edition": "summer",
                        "changed": True,
                        "snapshot_changed": True,
                        "package_version": "1.62-2026.51",
                        "previous_package_version": None,
                        "payload_sha256": "a" * 64,
                        "snapshot_sha256": "b" * 64,
                        "workshop_dir": "dist/workshop/summer",
                        "local_zip_path": "dist/local/summer.zip",
                        "snapshot_path": "dist/snapshots/summer.json",
                        "changelog_path": "CHANGELOG_SUMMER.md",
                        "validation_ok": True,
                        "candidate_state": {
                            "anchor_date": "2026-07-15",
                            "baseline_game_version": "1.62.3.3",
                            "country_count": 36,
                            "file_count": 579,
                            "package_version": "1.62-2026.51",
                            "payload_sha256": "a" * 64,
                            "snapshot_sha256": "b" * 64,
                        },
                    },
                    "winter": {
                        "edition": "winter",
                        "changed": False,
                        "snapshot_changed": False,
                        "package_version": "1.62-2026.50",
                        "previous_package_version": "1.62-2026.50",
                        "payload_sha256": "c" * 64,
                        "snapshot_sha256": "d" * 64,
                        "workshop_dir": "dist/workshop/winter",
                        "local_zip_path": "dist/local/winter.zip",
                        "snapshot_path": "dist/snapshots/winter.json",
                        "changelog_path": None,
                        "validation_ok": True,
                        "candidate_state": None,
                    },
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    rc = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(release_summary_path),
            "--receipt",
            str(forged_receipt_path),
            "--write-state",
        ]
    )
    cap = capsys.readouterr()
    assert rc == 1
    assert "ok=True" in cap.err
    assert state_path.read_bytes() == initial_state_bytes


@pytest.mark.parametrize(
    "bad_timeout",
    [0.0, -1.0, -0.001, math.nan, math.inf, -math.inf, True, False],
)
def test_wr05_run_steamcmd_publish_rejects_non_finite_non_positive_or_bool_timeouts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    bad_timeout: float,
) -> None:
    """WR-05: Reject NaN/Inf/<=0/bool timeouts before creating temp dirs or spawning SteamCMD."""
    from ets2_realism.cli import main

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    temp_root = tmp_path / "rt_wr05"
    temp_root.mkdir()

    runner_called = False

    def _never_called_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        nonlocal runner_called
        _ = (args, capture_output, text, encoding, errors, timeout, env, check)
        runner_called = True
        raise AssertionError("SteamCMD runner must not be invoked with invalid timeouts")

    creds = SteamCmdCredentials(
        username="timeout_guard_user",
        password="TimeoutGuardPass!1",
        shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
    )

    with pytest.raises(ValueError, match="bootstrap_timeout_seconds"):
        run_steamcmd_publish(
            steamcmd_executable=fake_steamcmd,
            vdf_path=vdf_path,
            edition="summer",
            publishedfileid=3123456789,
            auth_mode="totp",
            credentials=creds,
            temp_root=temp_root,
            bootstrap_timeout_seconds=bad_timeout,
            runner=_never_called_runner,
        )

    with pytest.raises(ValueError, match="upload_timeout_seconds"):
        run_steamcmd_publish(
            steamcmd_executable=fake_steamcmd,
            vdf_path=vdf_path,
            edition="summer",
            publishedfileid=3123456789,
            auth_mode="totp",
            credentials=creds,
            temp_root=temp_root,
            upload_timeout_seconds=bad_timeout,
            runner=_never_called_runner,
        )

    assert runner_called is False
    assert list(temp_root.iterdir()) == []

    # Also verify CLI rejects --bootstrap-timeout nan and --upload-timeout 0
    if not isinstance(bad_timeout, bool) and (math.isnan(bad_timeout) or bad_timeout == 0.0):
        monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
        monkeypatch.setenv("STEAM_USERNAME", "timeout_guard_user")
        monkeypatch.setenv("STEAM_PASSWORD", "TimeoutGuardPass!1")
        monkeypatch.setenv("STEAM_SHARED_SECRET", "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=")
        monkeypatch.setattr(subprocess, "run", _never_called_runner)
        receipt_out = tmp_path / "never_written_receipt.json"
        flag = "--bootstrap-timeout" if math.isnan(bad_timeout) else "--upload-timeout"
        rc = main(
            [
                "publish",
                "steamcmd-run",
                "--steamcmd",
                str(fake_steamcmd),
                "--vdf",
                str(vdf_path),
                "--edition",
                "summer",
                "--publishedfileid",
                "3123456789",
                "--receipt-out",
                str(receipt_out),
                "--temp-root",
                str(temp_root),
                flag,
                str(bad_timeout),
            ]
        )
        cap = capsys.readouterr()
        assert rc == 1
        assert "must be finite and > 0.0" in cap.err
        assert not receipt_out.exists()
        assert list(temp_root.iterdir()) == []


def test_wr06_secret_files_registered_for_shredding_before_write_on_chmod_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """WR-06: config.vdf copies and upload.runscript are zero-shredded if write/chmod fails."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    temp_root = tmp_path / "rt_wr06"
    temp_root.mkdir()

    shred_observations: list[tuple[str, bytes]] = []
    real_unlink = Path.unlink

    def _spying_unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name in {"upload.runscript", "config.vdf"} and self.is_file():
            shred_observations.append((self.name, self.read_bytes()))
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", _spying_unlink)
    real_chmod = os.chmod

    # Case 1: Second config.vdf chmod(0o600) fails after bytes hit disk -> both copies zero-shredded
    cfg_chmod_count = 0

    def _fail_second_cfg_chmod(path: os.PathLike[str] | str, mode: int) -> None:
        nonlocal cfg_chmod_count
        p = Path(path)
        if p.name == "config.vdf" and mode == 0o600:
            cfg_chmod_count += 1
            if cfg_chmod_count == 2:
                raise OSError("simulated chmod failure on second config.vdf")
        real_chmod(path, mode)

    config_vdf_b64 = base64.b64encode(
        b'"InstallConfigStore"\n{\n\t"ConnectCache"\t"SecretTokenValue123"\n}\n'
    ).decode("ascii")

    def _forbid_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (args, capture_output, text, encoding, errors, timeout, env, check)
        raise AssertionError("runner should not run after config failure")

    with monkeypatch.context() as mp:
        mp.setattr(os, "chmod", _fail_second_cfg_chmod)
        with pytest.raises(OSError, match=r"simulated chmod failure on second config\.vdf"):
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="summer",
                publishedfileid=3123456789,
                auth_mode="config_vdf",
                credentials=SteamCmdCredentials(
                    username="shred_cfg_user",
                    config_vdf_b64=config_vdf_b64,
                ),
                temp_root=temp_root,
                runner=_forbid_runner,
            )

    shredded_cfgs = [
        data for name, data in shred_observations if name == "config.vdf" and len(data) > 0
    ]
    assert len(shredded_cfgs) == 2
    assert all(set(data) == {0} for data in shredded_cfgs)
    assert list(temp_root.iterdir()) == []

    # Case 2: upload.runscript chmod(0o600) fails after bytes hit disk -> runscript zero-shredded
    shred_observations.clear()

    def _fail_runscript_chmod(path: os.PathLike[str] | str, mode: int) -> None:
        p = Path(path)
        if p.name == "upload.runscript" and mode == 0o600:
            raise OSError("simulated chmod failure on upload.runscript")
        real_chmod(path, mode)

    def _bootstrap_ok_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        assert argv == [str(fake_steamcmd), "+quit"]
        return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")

    with monkeypatch.context() as mp:
        mp.setattr(os, "chmod", _fail_runscript_chmod)
        with pytest.raises(OSError, match=r"simulated chmod failure on upload\.runscript"):
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="winter",
                publishedfileid=3123456789,
                auth_mode="totp",
                credentials=SteamCmdCredentials(
                    username="shred_totp_user",
                    password="ShredPassword!99",
                    shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
                ),
                temp_root=temp_root,
                min_totp_remaining_seconds=0.0,
                runner=_bootstrap_ok_runner,
                clock=lambda: 59.0,
                sleeper=lambda _: None,
            )

    shredded_scripts = [
        data for name, data in shred_observations if name == "upload.runscript" and len(data) > 0
    ]
    assert len(shredded_scripts) == 1
    assert set(shredded_scripts[0]) == {0}
    assert list(temp_root.iterdir()) == []


def test_steamcmd_cached_login_runscript_renders_and_rejects_secrets(tmp_path: Path) -> None:
    """D-05: cached_login renders passwordless login runscript and rejects password/totp_code."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)

    script = render_steamcmd_runscript(
        auth_mode="cached_login",
        username="local_user",
        vdf_path=vdf_path,
    )
    assert "\r" not in script
    assert script.endswith("\n")
    assert script.splitlines() == [
        "@ShutdownOnFailedCommand 1",
        "@NoPromptForPassword 1",
        'login "local_user"',
        f'workshop_build_item "{vdf_path.resolve()}"',
        "quit",
    ]

    secret_pw = "DoNotEchoPassword!42"
    with pytest.raises(ValueError, match="password") as pw_exc:
        render_steamcmd_runscript(
            auth_mode="cached_login",
            username="local_user",
            vdf_path=vdf_path,
            password=secret_pw,
        )
    assert secret_pw not in str(pw_exc.value)

    secret_totp = "PV9M4"
    with pytest.raises(ValueError, match="totp_code") as totp_exc:
        render_steamcmd_runscript(
            auth_mode="cached_login",
            username="local_user",
            vdf_path=vdf_path,
            totp_code=secret_totp,
        )
    assert secret_totp not in str(totp_exc.value)


def test_steamcmd_cached_login_preserves_native_home_passes_working_dir_shreds_and_succeeds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-05: cached_login preserves HOME/XDG_DATA_HOME, passes cwd, shreds script, returns proof."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    steamcmd_dir = tmp_path / "steamcmd_bin"
    steamcmd_dir.mkdir()
    fake_steamcmd = steamcmd_dir / "steamcmd.exe"
    fake_steamcmd.write_text("stub\n", encoding="utf-8")
    temp_root = tmp_path / "rt_cached_ok"
    temp_root.mkdir()

    sentinel_home = str(tmp_path / "native_home")
    sentinel_xdg = str(tmp_path / "native_xdg")
    monkeypatch.setenv("HOME", sentinel_home)
    monkeypatch.setenv("XDG_DATA_HOME", sentinel_xdg)

    shred_observations: list[bytes] = []
    real_unlink = Path.unlink

    def _spying_unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name == "upload.runscript" and self.is_file():
            shred_observations.append(self.read_bytes())
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", _spying_unlink)

    recorded_calls: list[tuple[list[str], str | Path | None, str | None, str | None]] = []
    captured_script_text: list[str] = []

    def _cwd_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, check)
        argv = list(args)
        assert env is not None
        recorded_calls.append((argv, cwd, env.get("HOME"), env.get("XDG_DATA_HOME")))
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        assert argv[1] == "+runscript"
        script_path = Path(argv[2])
        captured_script_text.append(script_path.read_text("utf-8"))
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout=(
                "Logging in user 'local_user' to Steam Public...Logged in OK\n"
                "PublishedFileID: 3123456789\n"
                "Committing update...Success.\n"
            ),
            stderr="",
        )

    sha = "b" * 64
    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="local_user"),
        layout="dir",
        temp_root=temp_root,
        working_dir=steamcmd_dir,
        payload_sha256=sha,
        package_version="1.62-2026.51",
        runner=_cwd_runner,
    )

    assert len(recorded_calls) == 2
    assert recorded_calls[0][0] == [str(fake_steamcmd), "+quit"]
    assert recorded_calls[1][0][1] == "+runscript"
    for _argv, call_cwd, call_home, call_xdg in recorded_calls:
        assert call_cwd == str(steamcmd_dir)
        assert call_home == sentinel_home
        assert call_xdg == sentinel_xdg

    assert len(captured_script_text) == 1
    assert 'login "local_user"' in captured_script_text[0]

    assert receipt.ok is True
    assert receipt.auth_mode == "cached_login"
    assert receipt.layout == "dir"
    assert receipt.bootstrap_exit_code == 0
    assert receipt.exit_code == 0
    assert receipt.success_confirmed is True
    assert receipt.publishedfileid_confirmed is True
    assert receipt.vdf_publishedfileid_matched is True
    assert receipt.auth_failure_reason is None
    assert receipt.error_summary is None
    assert receipt.payload_sha256 == sha
    assert receipt.package_version == "1.62-2026.51"
    assert "local_user" not in "\n".join(receipt.diagnostics).lower()

    assert len(shred_observations) == 1
    assert len(shred_observations[0]) > 0
    assert set(shred_observations[0]) == {0}
    assert list(temp_root.iterdir()) == []


def test_steamcmd_cached_login_rejects_secret_fields_without_echoing_secrets(
    tmp_path: Path,
) -> None:
    """D-05: cached_login rejects password, shared_secret_b64, and config_vdf_b64 without echo."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.exe"
    fake_steamcmd.write_text("stub\n", encoding="utf-8")
    temp_root = tmp_path / "rt_cached_reject"
    temp_root.mkdir()
    runner_called = False

    def _never_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        nonlocal runner_called
        runner_called = True
        _ = (args, capture_output, text, encoding, errors, timeout, env, check)
        raise AssertionError("runner must not be invoked when cached_login rejects secrets")

    bad_cases: list[tuple[SteamCmdCredentials, str, str]] = [
        (
            SteamCmdCredentials(username="local_user", password="ForbiddenPassword!99"),
            "password",
            "ForbiddenPassword!99",
        ),
        (
            SteamCmdCredentials(
                username="local_user",
                shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
            ),
            "shared_secret_b64",
            "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        (
            SteamCmdCredentials(
                username="local_user",
                config_vdf_b64=base64.b64encode(b"SecretConfigVdfBlob").decode("ascii"),
            ),
            "config_vdf_b64",
            base64.b64encode(b"SecretConfigVdfBlob").decode("ascii"),
        ),
    ]

    for creds, expected_field, secret_value in bad_cases:
        with pytest.raises(ValueError, match=expected_field) as exc_info:
            run_steamcmd_publish(
                steamcmd_executable=fake_steamcmd,
                vdf_path=vdf_path,
                edition="winter",
                publishedfileid=3123456789,
                auth_mode="cached_login",
                credentials=creds,
                temp_root=temp_root,
                runner=_never_runner,
            )
        assert secret_value not in str(exc_info.value)

    assert runner_called is False
    assert list(temp_root.iterdir()) == []


@pytest.mark.parametrize(
    ("steam_output", "expected_reason"),
    [
        (
            "Cached credentials not found for user 'MyRealLocalAccount'",
            "cached_credentials_missing",
        ),
        (
            "No cached credentials available for user 'MyRealLocalAccount'",
            "cached_credentials_missing",
        ),
        (
            "Logging in user 'MyRealLocalAccount' to Steam Public..."
            "FAILED login with result code 5",
            "cached_credentials_missing",
        ),
        (
            "Login Failure for user 'MyRealLocalAccount'",
            "cached_credentials_missing",
        ),
        (
            "Two-factor code mismatch for user 'MyRealLocalAccount'",
            "invalid_auth_code",
        ),
    ],
)
def test_steamcmd_cached_login_expired_cache_emits_refresh_hint_without_leaking_username(
    tmp_path: Path,
    steam_output: str,
    expected_reason: str,
) -> None:
    """D-05: expired cached_login emits steamcmd.exe +login refresh hint without real username."""
    assert classify_auth_failure(steam_output) == expected_reason

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    steamcmd_dir = tmp_path / "steamcmd_bin"
    steamcmd_dir.mkdir(exist_ok=True)
    fake_steamcmd = steamcmd_dir / "steamcmd.exe"
    fake_steamcmd.write_text("stub\n", encoding="utf-8")

    def _expired_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, cwd, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=5,
            stdout=f"{steam_output}\n",
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="MyRealLocalAccount"),
        temp_root=tmp_path / f"rt_expired_{expected_reason}",
        working_dir=steamcmd_dir,
        runner=_expired_runner,
    )

    assert receipt.ok is False
    assert receipt.auth_mode == "cached_login"
    assert receipt.auth_failure_reason == expected_reason
    assert receipt.error_summary is not None
    assert "steamcmd.exe +login <user>" in receipt.error_summary
    assert "myreallocalaccount" not in receipt.error_summary.lower()
    assert receipt.diagnostics, "Expected allowlisted diagnostic line for expired cached_login"
    assert "myreallocalaccount" not in "\n".join(receipt.diagnostics).lower()


def test_steamcmd_working_dir_none_omits_cwd_kwarg_for_legacy_runners(tmp_path: Path) -> None:
    """D-05: working_dir=None invokes SubprocessRunner without cwd so Phase 13 fakes stay green."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.exe"
    fake_steamcmd.write_text("stub\n", encoding="utf-8")

    def _legacy_runner_without_cwd(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="winter",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="legacy_runner_user"),
        temp_root=tmp_path / "rt_legacy_runner",
        runner=_legacy_runner_without_cwd,
    )

    assert receipt.ok is True
    assert receipt.auth_mode == "cached_login"


def test_resolve_steamcmd_executable_handles_relative_and_bare_path_names(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CR-04: resolve relative and bare PATH steamcmd paths so working_dir never double-prefixes."""
    from ets2_realism.publish.steamcmd import resolve_steamcmd_executable

    tools_dir = tmp_path / "tools" / "steamcmd"
    tools_dir.mkdir(parents=True)
    exe_file = tools_dir / "steamcmd.exe"
    exe_file.write_text("stub\n", encoding="utf-8")

    # 1. Relative path resolves against CWD to an absolute path
    monkeypatch.chdir(tmp_path)
    resolved_rel = resolve_steamcmd_executable(Path("tools/steamcmd/steamcmd.exe"))
    assert resolved_rel.is_absolute()
    assert resolved_rel == exe_file.resolve()

    # 2. Bare executable name resolves via shutil.which (not CWD)
    def _fake_which(cmd: str) -> str | None:
        return str(exe_file) if cmd == "steamcmd.exe" else None

    monkeypatch.setattr("ets2_realism.publish.steamcmd.shutil.which", _fake_which)
    resolved_bare = resolve_steamcmd_executable(Path("steamcmd.exe"))
    assert resolved_bare.is_absolute()
    assert resolved_bare == exe_file.resolve()
    assert resolved_bare.parent == tools_dir.resolve()

    # 3. run_steamcmd_publish resolves relative steamcmd_executable when working_dir is set
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    seen_calls: list[tuple[list[str], str | None]] = []

    def _capture_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        seen_calls.append((argv, str(cwd) if cwd is not None else None))
        if "+quit" in argv:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=Path("tools/steamcmd/steamcmd.exe"),
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="rel_user"),
        temp_root=tmp_path / "rt_rel",
        working_dir=tools_dir.resolve(),
        runner=_capture_runner,
    )
    assert receipt.ok is True
    assert len(seen_calls) == 2
    for argv, cwd_val in seen_calls:
        assert Path(argv[0]).is_absolute()
        assert Path(argv[0]) == exe_file.resolve()
        assert cwd_val == str(tools_dir.resolve())


@pytest.mark.parametrize(
    ("bad_sha", "bad_version", "expected_field"),
    [
        ("not-hex", "1.62.20261225", "payload_sha256"),
        ("A" * 64, "1.62.20261225", "payload_sha256"),
        ("a" * 63, "1.62.20261225", "payload_sha256"),
        ("a" * 65, "1.62.20261225", "payload_sha256"),
        ("a" * 64, "", "package_version"),
    ],
)
def test_steamcmd_receipt_constraints_and_upfront_fail_fast(
    tmp_path: Path,
    bad_sha: str,
    bad_version: str,
    expected_field: str,
) -> None:
    """D-04 (13 IN-03): Receipt enforces SHA-256 hex & non-empty version; runner fails fast."""
    with pytest.raises(ValidationError, match=expected_field):
        SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3123456789,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            payload_sha256=bad_sha,
            package_version=bad_version,
        )

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    temp_root = tmp_path / "rt_fail_fast"
    temp_root.mkdir()
    calls: list[list[str]] = []

    def _never_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        calls.append(list(args))
        return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")

    with pytest.raises(ValueError, match=expected_field):
        run_steamcmd_publish(
            steamcmd_executable=fake_steamcmd,
            vdf_path=vdf_path,
            edition="summer",
            publishedfileid=3123456789,
            auth_mode="cached_login",
            credentials=SteamCmdCredentials(username="fail_fast_user"),
            temp_root=temp_root,
            payload_sha256=bad_sha,
            package_version=bad_version,
            runner=_never_runner,
        )

    assert calls == []
    assert list(temp_root.iterdir()) == []


@pytest.mark.parametrize(
    ("steam_output", "auth_mode", "expected_reason"),
    [
        (
            "Logging in user 'bot' to Steam Public...FAILED login with result code 5",
            "totp",
            "invalid_password",
        ),
        (
            "Login Failure",
            "totp",
            "invalid_password",
        ),
        (
            "Logging in user 'bot' to Steam Public...FAILED login with result code 5",
            "cached_login",
            "cached_credentials_missing",
        ),
        (
            "Login Failure",
            "cached_login",
            "cached_credentials_missing",
        ),
        (
            "Logging in user 'bot' to Steam Public...FAILED login with result code 5",
            "config_vdf",
            "cached_credentials_missing",
        ),
        (
            "Login Failure",
            "config_vdf",
            "cached_credentials_missing",
        ),
        (
            "Logging in user 'bot' to Steam Public...FAILED login with result code 5",
            None,
            "cached_credentials_missing",
        ),
        (
            "Login Failure",
            None,
            "cached_credentials_missing",
        ),
        (
            "Cached credentials not found\nLogin Failure",
            "totp",
            "cached_credentials_missing",
        ),
        (
            "No cached credentials\nFAILED login with result code 5",
            "totp",
            "cached_credentials_missing",
        ),
        (
            "Cached credentials not found",
            "cached_login",
            "cached_credentials_missing",
        ),
        (
            "No cached credentials",
            "config_vdf",
            "cached_credentials_missing",
        ),
    ],
)
def test_classify_auth_failure_and_evaluate_output_mode_aware(
    steam_output: str,
    auth_mode: SteamAuthMode | None,
    expected_reason: str,
) -> None:
    """D-07 (14 IN-04): EResult 5 / Login Failure classifies mode-awarely across helpers."""
    assert classify_auth_failure(steam_output, auth_mode=auth_mode) == expected_reason
    ok_confirmed, _, reason, error_summary = evaluate_steamcmd_output(
        steam_output,
        "",
        exit_code=5,
        expected_publishedfileid=3123456789,
        auth_mode=auth_mode,
    )
    assert ok_confirmed is False
    assert reason == expected_reason
    assert error_summary == f"SteamCMD authentication failed ({expected_reason})"


@pytest.mark.parametrize(
    ("steam_output", "fail_in_bootstrap"),
    [
        ("FAILED login with result code 5", False),
        ("Login Failure", False),
        ("FAILED login with result code 5", True),
    ],
)
def test_run_steamcmd_publish_totp_threads_auth_mode_for_invalid_password(
    tmp_path: Path,
    steam_output: str,
    fail_in_bootstrap: bool,
) -> None:
    """D-07 (14 IN-04): run_steamcmd_publish threads auth_mode='totp' into bootstrap & upload."""
    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    def _runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            if fail_in_bootstrap:
                return subprocess.CompletedProcess(
                    args=argv, returncode=5, stdout=f"{steam_output}\n", stderr=""
                )
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv, returncode=5, stdout=f"{steam_output}\n", stderr=""
        )

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="totp_user",
            password="WrongPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=tmp_path / "rt_totp_invalid_pw",
        min_totp_remaining_seconds=0.0,
        runner=_runner,
    )

    assert receipt.ok is False
    assert receipt.auth_mode == "totp"
    assert receipt.auth_failure_reason == "invalid_password"
    assert receipt.error_summary is not None
    assert "steamcmd.exe +login <user>" not in receipt.error_summary


# ---------------------------------------------------------------------------
# Phase 16 (Plan 16-02): SteamCmdPublishReceipt smoke_probe & barrel exports
# ---------------------------------------------------------------------------


def test_receipt_v20_backward_compat_omitting_smoke_probe(tmp_path: Path) -> None:
    """D-11/D-12: Legacy v2.0 receipt JSON lacking 'smoke_probe' loads with smoke_probe=None."""
    import json

    from ets2_realism.publish.smoke_probe import SmokeProbeResult

    legacy_payload = {
        "auth_failure_reason": None,
        "auth_mode": "totp",
        "bootstrap_exit_code": 0,
        "diagnostics": ["Committing update...Success."],
        "edition": "summer",
        "error_summary": None,
        "exit_code": 0,
        "layout": "dir",
        "ok": True,
        "package_version": "1.62-2026.51",
        "payload_sha256": "a" * 64,
        "publishedfileid": 3123456789,
        "publishedfileid_confirmed": True,
        "schema_version": 1,
        "success_confirmed": True,
        "vdf_publishedfileid_matched": True,
    }
    raw_json = json.dumps(legacy_payload, indent=2, sort_keys=True) + "\n"

    parsed = SteamCmdPublishReceipt.model_validate_json(raw_json)
    assert parsed.schema_version == 1
    assert parsed.ok is True
    assert parsed.smoke_probe is None

    legacy_path = tmp_path / "legacy_v20_receipt.json"
    legacy_path.write_bytes(raw_json.encode("utf-8"))
    loaded = load_publish_receipt(legacy_path)
    assert loaded == parsed
    assert loaded.smoke_probe is None

    probe = SmokeProbeResult(
        publishedfileid=3123456789,
        status="verified",
        verified=True,
        strict=False,
        pre_time_updated=1700000000,
        post_time_updated=1700000120,
        attempts=2,
        http_status=200,
        steam_result=1,
        detail=None,
    )
    with_probe = SteamCmdPublishReceipt(
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3123456789,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        smoke_probe=probe,
    )
    probe_path = tmp_path / "receipt_with_probe.json"
    write_publish_receipt(with_probe, probe_path)
    assert load_publish_receipt(probe_path) == with_probe


def test_receipt_strict_smoke_probe_ok_invariants(tmp_path: Path) -> None:
    """D-13/D-14: Strict unverified smoke_probe rejects ok=True while warn-only allows ok=True."""
    import json

    from ets2_realism.publish.smoke_probe import SmokeProbeResult, SmokeProbeStatus

    non_verified_statuses: tuple[SmokeProbeStatus, ...] = (
        "stale_timestamp",
        "inaccessible_or_private",
        "baseline_unavailable",
        "api_error",
        "skipped",
    )

    for status in non_verified_statuses:
        strict_failed_probe = SmokeProbeResult(
            publishedfileid=3123456789,
            status=status,
            verified=False,
            strict=True,
            pre_time_updated=1700000000,
            post_time_updated=1700000000 if status == "stale_timestamp" else None,
            attempts=0 if status == "skipped" else 5,
            http_status=None if status == "skipped" else 200,
            steam_result=1 if status == "stale_timestamp" else None,
            detail=f"probe status {status}",
        )
        # Direct construction with ok=True MUST fail.
        with pytest.raises(ValidationError, match="smoke_probe"):
            SteamCmdPublishReceipt(
                edition="summer",
                auth_mode="totp",
                layout="dir",
                publishedfileid=3123456789,
                ok=True,
                exit_code=0,
                bootstrap_exit_code=0,
                success_confirmed=True,
                publishedfileid_confirmed=True,
                vdf_publishedfileid_matched=True,
                smoke_probe=strict_failed_probe,
            )

        # Forged JSON on disk with ok=True MUST also fail via load_publish_receipt().
        forged_payload: dict[str, object] = {
            "auth_failure_reason": None,
            "auth_mode": "totp",
            "bootstrap_exit_code": 0,
            "diagnostics": [],
            "edition": "summer",
            "error_summary": None,
            "exit_code": 0,
            "layout": "dir",
            "ok": True,
            "package_version": "1.62-2026.51",
            "payload_sha256": "b" * 64,
            "publishedfileid": 3123456789,
            "publishedfileid_confirmed": True,
            "schema_version": 1,
            "smoke_probe": strict_failed_probe.model_dump(mode="json"),
            "success_confirmed": True,
            "vdf_publishedfileid_matched": True,
        }
        forged_path = tmp_path / f"forged_{status}.json"
        forged_path.write_bytes((json.dumps(forged_payload, indent=2) + "\n").encode("utf-8"))
        with pytest.raises(ValidationError, match="smoke_probe"):
            load_publish_receipt(forged_path)

        # Valid strict failure receipt: ok=False with all 5 SteamCMD proof flags True.
        strict_fail_receipt = SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3123456789,
            ok=False,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            auth_failure_reason=None,
            error_summary=f"Strict smoke probe failed ({status}): probe status {status}",
            smoke_probe=strict_failed_probe,
        )
        assert strict_fail_receipt.ok is False
        assert strict_fail_receipt.success_confirmed is True
        assert strict_fail_receipt.publishedfileid_confirmed is True
        assert strict_fail_receipt.vdf_publishedfileid_matched is True

        # Warn-only mode: strict=False with verified=False keeps ok=True valid (D-13).
        warn_probe = strict_failed_probe.model_copy(update={"strict": False})
        warn_receipt = SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3123456789,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            smoke_probe=warn_probe,
        )
        assert warn_receipt.ok is True
        assert warn_receipt.smoke_probe == warn_probe

    # Strict + verified=True keeps ok=True valid.
    strict_ok_probe = SmokeProbeResult(
        publishedfileid=3123456789,
        status="verified",
        verified=True,
        strict=True,
        pre_time_updated=1700000000,
        post_time_updated=1700000050,
        attempts=1,
        http_status=200,
        steam_result=1,
        detail=None,
    )
    strict_ok_receipt = SteamCmdPublishReceipt(
        edition="winter",
        auth_mode="cached_login",
        layout="dir",
        publishedfileid=3123456789,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        smoke_probe=strict_ok_probe,
    )
    assert strict_ok_receipt.ok is True
    assert strict_ok_receipt.smoke_probe == strict_ok_probe


def test_publish_barrel_exports_phase16_smoke_probe_symbols_in_ruf022_order() -> None:
    """Verify ets2_realism.publish exports all 15 smoke_probe symbols in strict RUF022 order."""
    import ets2_realism.publish as publish_pkg
    from ets2_realism.publish import smoke_probe as smoke_probe_module

    expected_phase16 = {
        "DEFAULT_SMOKE_PROBE_BACKOFF_SECONDS",
        "DEFAULT_SMOKE_PROBE_CLOCK_SKEW_SECONDS",
        "DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS",
        "DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS",
        "MAX_SMOKE_PROBE_DETAIL_LEN",
        "MAX_SMOKE_PROBE_RESPONSE_BYTES",
        "STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL",
        "SmokeProbeResult",
        "SmokeProbeStatus",
        "SteamWebApiPostTransport",
        "SteamWebApiResponse",
        "query_published_file_details",
        "render_smoke_probe_result_text",
        "run_post_upload_smoke_probe",
        "serialize_smoke_probe_result_bytes",
    }
    assert expected_phase16 == set(smoke_probe_module.__all__)
    assert expected_phase16 <= set(publish_pkg.__all__)
    assert len(publish_pkg.__all__) == len(set(publish_pkg.__all__))
    assert publish_pkg.__all__ == sorted(
        publish_pkg.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
    for name in expected_phase16:
        assert hasattr(publish_pkg, name), f"Missing barrel attribute {name!r}"
        assert getattr(publish_pkg, name) is getattr(smoke_probe_module, name)
    assert steamcmd_module.__all__ == sorted(steamcmd_module.__all__)


# ---------------------------------------------------------------------------
# Phase 16 (Plan 16-02 Task 2): run_steamcmd_publish pre-TOTP & post-shred probe
# ---------------------------------------------------------------------------


def _steam_api_item_json(
    publishedfileid: int,
    *,
    result: int = 1,
    time_updated: int | None = 1700000000,
) -> bytes:
    import json

    entry: dict[str, object] = {
        "publishedfileid": str(publishedfileid),
        "result": result,
    }
    if time_updated is not None:
        entry["time_updated"] = time_updated
    return json.dumps({"response": {"publishedfiledetails": [entry]}}).encode("utf-8")


def test_run_steamcmd_publish_smoke_probe_pre_totp_and_post_shred_order(
    tmp_path: Path,
) -> None:
    """D-10/T-16-05/06: pre-probe before +quit/TOTP, secret shred & rmtree before post-probe."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    temp_root = tmp_path / "rt_order"
    temp_root.mkdir()

    events: list[str] = []
    sleeps: list[float] = []
    captured_work_dir: list[Path] = []
    captured_runscript: list[Path] = []
    probe_call_count = 0

    def _transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal probe_call_count
        _ = (url, body, headers, timeout_seconds)
        probe_call_count += 1
        if probe_call_count == 1:
            events.append("pre_probe")
            assert list(temp_root.iterdir()) == []
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_steam_api_item_json(3123456789, time_updated=1700000000),
            )
        events.append(f"post_probe:{probe_call_count - 1}")
        # Ephemeral work_dir and 0600 runscript MUST already be shredded and removed.
        assert captured_work_dir, "upload step must have run before post_probe"
        assert not captured_runscript[0].exists()
        assert not captured_work_dir[0].exists()
        assert list(temp_root.iterdir()) == []
        ts = 1700000000 if probe_call_count == 2 else 1700000120
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=ts),
        )

    def _runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            events.append("bootstrap:+quit")
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        events.append("upload:+runscript")
        rs_path = Path(argv[2])
        assert rs_path.is_file()
        captured_runscript.append(rs_path)
        captured_work_dir.append(rs_path.parent)
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    def _sleeper(seconds: float) -> None:
        sleeps.append(seconds)
        events.append(f"sleep:{seconds:.1f}")

    receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="totp",
        credentials=SteamCmdCredentials(
            username="order_user",
            password="OrderPassword!1",
            shared_secret_b64="MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=",
        ),
        temp_root=temp_root,
        min_totp_remaining_seconds=0.0,
        on_dynamic_secret=lambda code: events.append(f"dynamic_secret:{code}"),
        runner=_runner,
        clock=lambda: 59.0,
        sleeper=_sleeper,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=_transport,
    )

    assert events == [
        "pre_probe",
        "bootstrap:+quit",
        "dynamic_secret:PV9M4",
        "upload:+runscript",
        "post_probe:1",
        "sleep:3.0",
        "post_probe:2",
    ]
    assert sleeps == [3.0]
    assert receipt.ok is True
    assert receipt.smoke_probe is not None
    assert receipt.smoke_probe.status == "verified"
    assert receipt.smoke_probe.verified is True
    assert receipt.smoke_probe.strict is False
    assert receipt.smoke_probe.pre_time_updated == 1700000000
    assert receipt.smoke_probe.post_time_updated == 1700000120
    assert receipt.smoke_probe.attempts == 2
    assert receipt.smoke_probe.http_status == 200
    assert receipt.smoke_probe.steam_result == 1

    # Also prove config_vdf secret files are shredded & removed before post_probe runs.
    cfg_temp_root = tmp_path / "rt_order_cfg"
    cfg_temp_root.mkdir()
    cfg_b64 = base64.b64encode(b'"InstallConfigStore" { "ConnectCache" { "u" "tok" } }\n').decode(
        "ascii"
    )
    cfg_paths_seen: list[Path] = []
    cfg_probe_calls = 0

    def _cfg_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal cfg_probe_calls
        _ = (url, body, headers, timeout_seconds)
        cfg_probe_calls += 1
        if cfg_probe_calls == 1:
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_steam_api_item_json(3123456789, time_updated=1700000200),
            )
        assert cfg_paths_seen
        for path in cfg_paths_seen:
            assert not path.exists()
        assert list(cfg_temp_root.iterdir()) == []
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=1700000250),
        )

    def _cfg_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            assert env is not None
            home = Path(env["HOME"])
            cfg1 = home / "Steam" / "config" / "config.vdf"
            cfg2 = home / ".local" / "share" / "Steam" / "config" / "config.vdf"
            assert cfg1.is_file() and cfg2.is_file()
            cfg_paths_seen.extend([cfg1, cfg2, home.parent])
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        cfg_paths_seen.append(Path(argv[2]))
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    cfg_receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="winter",
        publishedfileid=3123456789,
        auth_mode="config_vdf",
        credentials=SteamCmdCredentials(username="cfg_user", config_vdf_b64=cfg_b64),
        temp_root=cfg_temp_root,
        runner=_cfg_runner,
        clock=lambda: 1700000210.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        smoke_probe_transport=_cfg_transport,
    )
    assert cfg_receipt.ok is True
    assert cfg_receipt.smoke_probe is not None
    assert cfg_receipt.smoke_probe.status == "verified"
    assert cfg_probe_calls == 2


@pytest.mark.parametrize(
    "failure_mode",
    [
        "bootstrap_timeout",
        "bootstrap_oserror",
        "bootstrap_nonzero",
        "upload_timeout",
        "upload_oserror",
        "upload_nonzero",
        "missing_success",
    ],
)
def test_run_steamcmd_publish_smoke_probe_disabled_vs_skipped_on_failure(
    tmp_path: Path,
    failure_mode: str,
) -> None:
    """D-01/D-12: smoke_probe=False skips all HTTP; smoke_probe=True skips post-probe on fail."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    def _make_failing_runner() -> Any:
        def _runner(
            args: Sequence[str],
            *,
            capture_output: bool = True,
            text: bool = True,
            encoding: str | None = "utf-8",
            errors: str | None = "replace",
            timeout: float | None = None,
            env: Mapping[str, str] | None = None,
            check: bool = False,
        ) -> subprocess.CompletedProcess[str]:
            _ = (capture_output, text, encoding, errors, timeout, env, check)
            argv = list(args)
            if argv == [str(fake_steamcmd), "+quit"]:
                if failure_mode == "bootstrap_timeout":
                    raise subprocess.TimeoutExpired(cmd=argv, timeout=1.0, output="", stderr="")
                if failure_mode == "bootstrap_oserror":
                    raise OSError("steamcmd missing")
                if failure_mode == "bootstrap_nonzero":
                    return subprocess.CompletedProcess(
                        args=argv, returncode=7, stdout="ERROR! boot fail\n", stderr=""
                    )
                return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
            if failure_mode == "upload_timeout":
                raise subprocess.TimeoutExpired(cmd=argv, timeout=1.0, output="", stderr="")
            if failure_mode == "upload_oserror":
                raise OSError("upload spawn failed")
            if failure_mode == "upload_nonzero":
                return subprocess.CompletedProcess(
                    args=argv, returncode=5, stdout="ERROR! upload failed\n", stderr=""
                )
            return subprocess.CompletedProcess(
                args=argv,
                returncode=0,
                stdout="PublishedFileID: 3123456789\nDone without marker\n",
                stderr="",
            )

        return _runner

    # 1. smoke_probe=False (default): zero HTTP calls, smoke_probe is None.
    disabled_calls = 0

    def _forbid_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal disabled_calls
        _ = (url, body, headers, timeout_seconds)
        disabled_calls += 1
        raise AssertionError("transport must not be invoked when smoke_probe=False")

    disabled_receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="skip_user"),
        temp_root=tmp_path / f"rt_dis_{failure_mode}",
        runner=_make_failing_runner(),
        smoke_probe=False,
        smoke_probe_transport=_forbid_transport,
    )
    assert disabled_calls == 0
    assert disabled_receipt.ok is False
    assert disabled_receipt.smoke_probe is None

    # 2. smoke_probe=True: pre-probe runs once; zero post-probe calls; status="skipped".
    enabled_calls = 0

    def _pre_only_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal enabled_calls
        _ = (url, body, headers, timeout_seconds)
        enabled_calls += 1
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=1700000333),
        )

    skipped_receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="skip_user"),
        temp_root=tmp_path / f"rt_en_{failure_mode}",
        runner=_make_failing_runner(),
        clock=lambda: 1700000400.0,
        smoke_probe=True,
        strict_smoke_probe=True,
        smoke_probe_transport=_pre_only_transport,
    )
    assert enabled_calls == 1
    assert skipped_receipt.ok is False
    assert skipped_receipt.smoke_probe is not None
    assert skipped_receipt.smoke_probe.status == "skipped"
    assert skipped_receipt.smoke_probe.verified is False
    assert skipped_receipt.smoke_probe.strict is True
    assert skipped_receipt.smoke_probe.attempts == 0
    assert skipped_receipt.smoke_probe.pre_time_updated == 1700000333
    assert skipped_receipt.smoke_probe.post_time_updated is None

    # 3. Pre-probe failed (503) + failed upload -> status="skipped" with pre_time_updated=None.
    pre_fail_calls = 0

    def _pre_fail_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal pre_fail_calls
        _ = (url, body, headers, timeout_seconds)
        pre_fail_calls += 1
        return SteamWebApiResponse(status_code=503, headers={}, body=b"")

    skipped_none_pre = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="skip_user"),
        temp_root=tmp_path / f"rt_prefail_{failure_mode}",
        runner=_make_failing_runner(),
        clock=lambda: 1700000400.0,
        smoke_probe=True,
        smoke_probe_transport=_pre_fail_transport,
    )
    assert pre_fail_calls == 1
    assert skipped_none_pre.smoke_probe is not None
    assert skipped_none_pre.smoke_probe.status == "skipped"
    assert skipped_none_pre.smoke_probe.pre_time_updated is None


def test_run_steamcmd_publish_smoke_probe_pre_failure_uses_clock_skew_fallback(
    tmp_path: Path,
) -> None:
    """D-06/D-07: Pre-probe 503/timeout never aborts upload; post-probe uses upload_started-120."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    def _ok_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    # Case 1: pre-probe returns HTTP 503; post returns exact inclusive boundary (start - 120).
    calls_1 = 0

    def _transport_boundary_ok(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal calls_1
        _ = (url, body, headers, timeout_seconds)
        calls_1 += 1
        if calls_1 == 1:
            return SteamWebApiResponse(status_code=503, headers={}, body=b"")
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=1700001000 - 120),
        )

    receipt_ok = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="skew_user"),
        temp_root=tmp_path / "rt_skew_ok",
        runner=_ok_runner,
        clock=lambda: 1700001000.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        smoke_probe_transport=_transport_boundary_ok,
    )
    assert calls_1 == 2
    assert receipt_ok.ok is True
    assert receipt_ok.smoke_probe is not None
    assert receipt_ok.smoke_probe.status == "verified"
    assert receipt_ok.smoke_probe.verified is True
    assert receipt_ok.smoke_probe.pre_time_updated is None
    assert receipt_ok.smoke_probe.post_time_updated == 1700000880
    assert receipt_ok.smoke_probe.attempts == 1

    # Case 2: pre-probe raises TimeoutError; post returns start - 121 -> baseline_unavailable.
    calls_2 = 0
    sleeps_2: list[float] = []

    def _transport_boundary_stale(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal calls_2
        _ = (url, body, headers, timeout_seconds)
        calls_2 += 1
        if calls_2 == 1:
            raise TimeoutError("pre-probe timed out")
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=1700001000 - 121),
        )

    receipt_warn = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="skew_user"),
        temp_root=tmp_path / "rt_skew_warn",
        runner=_ok_runner,
        clock=lambda: 1700001000.0,
        sleeper=sleeps_2.append,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=_transport_boundary_stale,
    )
    assert calls_2 == 6  # 1 pre + 5 post
    assert sleeps_2 == [3.0, 6.0, 12.0, 24.0]
    assert receipt_warn.ok is True
    assert receipt_warn.smoke_probe is not None
    assert receipt_warn.smoke_probe.status == "baseline_unavailable"
    assert receipt_warn.smoke_probe.verified is False
    assert receipt_warn.smoke_probe.pre_time_updated is None
    assert receipt_warn.smoke_probe.post_time_updated == 1700000879
    assert receipt_warn.smoke_probe.attempts == 5


@pytest.mark.parametrize(
    ("post_kind", "expected_status"),
    [
        ("stale_equal", "stale_timestamp"),
        ("result_9", "inaccessible_or_private"),
        ("http_400", "api_error"),
    ],
)
def test_run_steamcmd_publish_smoke_probe_warn_vs_strict_and_ledger_finalization(
    tmp_path: Path,
    post_kind: str,
    expected_status: str,
) -> None:
    """D-13/D-14: Warn-only advances ledger; strict-mode flips ok=False & blocks ledger."""
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
    )
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    prior_state = PublishedEditionState(
        anchor_date="2026-12-20",
        baseline_game_version="1.62",
        country_count=35,
        file_count=37,
        package_version="1.62-2026.51",
        payload_sha256="1" * 64,
        snapshot_sha256="2" * 64,
    )
    candidate_state = PublishedEditionState(
        anchor_date="2026-12-27",
        baseline_game_version="1.62",
        country_count=35,
        file_count=37,
        package_version="1.62-2026.52",
        payload_sha256="3" * 64,
        snapshot_sha256="4" * 64,
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_state})

    def _ok_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    def _make_transport() -> Any:
        call_idx = 0

        def _transport(
            url: str,
            body: bytes,
            headers: Mapping[str, str],
            timeout_seconds: float,
        ) -> SteamWebApiResponse:
            nonlocal call_idx
            _ = (url, body, headers, timeout_seconds)
            call_idx += 1
            if call_idx == 1:
                return SteamWebApiResponse(
                    status_code=200,
                    headers={},
                    body=_steam_api_item_json(3123456789, time_updated=1700000500),
                )
            if post_kind == "stale_equal":
                return SteamWebApiResponse(
                    status_code=200,
                    headers={},
                    body=_steam_api_item_json(3123456789, time_updated=1700000500),
                )
            if post_kind == "result_9":
                return SteamWebApiResponse(
                    status_code=200,
                    headers={},
                    body=_steam_api_item_json(3123456789, result=9, time_updated=None),
                )
            return SteamWebApiResponse(status_code=400, headers={}, body=b"bad request")

        return _transport

    # 1. Warn-by-default (strict_smoke_probe=False): receipt.ok=True -> ledger advances.
    warn_receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="warn_user"),
        temp_root=tmp_path / f"rt_warn_{post_kind}",
        payload_sha256=candidate_state.payload_sha256,
        package_version=candidate_state.package_version,
        runner=_ok_runner,
        clock=lambda: 1700000600.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=_make_transport(),
    )
    assert warn_receipt.ok is True
    assert warn_receipt.error_summary is None
    assert warn_receipt.smoke_probe is not None
    assert warn_receipt.smoke_probe.status == expected_status
    assert warn_receipt.smoke_probe.verified is False
    assert warn_receipt.smoke_probe.strict is False

    warn_fin = finalize_published_ledger(
        existing_ledger,
        {"summer": candidate_state},
        [warn_receipt],
        changed_editions=["summer"],
    )
    assert warn_fin.advanced_editions == ["summer"]
    assert warn_fin.failed_editions == []
    assert warn_fin.ledger.editions["summer"] == candidate_state

    # 2. Strict mode (strict_smoke_probe=True): receipt.ok=False with 5 proofs True -> blocked.
    strict_receipt = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="strict_user"),
        temp_root=tmp_path / f"rt_strict_{post_kind}",
        payload_sha256=candidate_state.payload_sha256,
        package_version=candidate_state.package_version,
        runner=_ok_runner,
        clock=lambda: 1700000600.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        strict_smoke_probe=True,
        smoke_probe_transport=_make_transport(),
    )
    assert strict_receipt.ok is False
    assert strict_receipt.bootstrap_exit_code == 0
    assert strict_receipt.exit_code == 0
    assert strict_receipt.success_confirmed is True
    assert strict_receipt.publishedfileid_confirmed is True
    assert strict_receipt.vdf_publishedfileid_matched is True
    assert strict_receipt.auth_failure_reason is None
    assert strict_receipt.error_summary is not None
    assert strict_receipt.error_summary.startswith("Strict smoke probe failed")
    assert strict_receipt.smoke_probe is not None
    assert strict_receipt.smoke_probe.status == expected_status
    assert strict_receipt.smoke_probe.verified is False
    assert strict_receipt.smoke_probe.strict is True

    strict_fin = finalize_published_ledger(
        existing_ledger,
        {"summer": candidate_state},
        [strict_receipt],
        changed_editions=["summer"],
    )
    assert strict_fin.advanced_editions == []
    assert strict_fin.failed_editions == ["summer"]
    assert strict_fin.retained_editions == ["summer"]
    assert strict_fin.ledger.editions["summer"] == prior_state


def test_run_steamcmd_publish_rejects_strict_smoke_probe_when_disabled(tmp_path: Path) -> None:
    """Reject strict_smoke_probe=True when smoke_probe=False before spawning SteamCMD."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")
    temp_root = tmp_path / "rt_invalid_strict"
    temp_root.mkdir()

    def _forbid_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (args, capture_output, text, encoding, errors, timeout, env, check)
        raise AssertionError("SteamCMD must not be invoked for invalid smoke_probe flags")

    def _forbid_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, body, headers, timeout_seconds)
        raise AssertionError("transport must not be invoked for invalid smoke_probe flags")

    with pytest.raises(ValueError, match="strict_smoke_probe"):
        run_steamcmd_publish(
            steamcmd_executable=fake_steamcmd,
            vdf_path=vdf_path,
            edition="summer",
            publishedfileid=3123456789,
            auth_mode="cached_login",
            credentials=SteamCmdCredentials(username="invalid_user"),
            temp_root=temp_root,
            runner=_forbid_runner,
            smoke_probe=False,
            strict_smoke_probe=True,
            smoke_probe_transport=_forbid_transport,
        )

    assert list(temp_root.iterdir()) == []


@pytest.mark.parametrize(
    "exc_factory",
    [
        lambda: http.client.IncompleteRead(b'{"response":'),
        lambda: http.client.BadStatusLine("HTTP/1.1"),
    ],
)
def test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions(
    tmp_path: Path,
    exc_factory: Any,
) -> None:
    """CR-01: Hook A never aborts on HTTPException; Hook B warn-only keeps ok=True & advances."""
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
    )
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    vdf_path = _write_minimal_test_vdf(tmp_path, 3123456789)
    fake_steamcmd = tmp_path / "steamcmd.sh"
    fake_steamcmd.write_text("#!/bin/sh\n", encoding="utf-8")

    prior_state = PublishedEditionState(
        anchor_date="2026-12-20",
        baseline_game_version="1.62",
        country_count=35,
        file_count=37,
        package_version="1.62-2026.51",
        payload_sha256="1" * 64,
        snapshot_sha256="2" * 64,
    )
    candidate_state = PublishedEditionState(
        anchor_date="2026-12-27",
        baseline_game_version="1.62",
        country_count=35,
        file_count=37,
        package_version="1.62-2026.52",
        payload_sha256="3" * 64,
        snapshot_sha256="4" * 64,
    )
    existing_ledger = PublishedLedger(editions={"summer": prior_state})

    def _ok_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        _ = (capture_output, text, encoding, errors, timeout, env, check)
        argv = list(args)
        if argv == [str(fake_steamcmd), "+quit"]:
            return subprocess.CompletedProcess(args=argv, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            args=argv,
            returncode=0,
            stdout="PublishedFileID: 3123456789\nCommitting update...Success.\n",
            stderr="",
        )

    # 1. Hook A raises HTTPException -> upload still runs and Hook B verifies via clock-skew
    hook_a_calls = 0

    def _hook_a_fail_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal hook_a_calls
        _ = (url, body, headers, timeout_seconds)
        hook_a_calls += 1
        if hook_a_calls == 1:
            raise exc_factory()
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_steam_api_item_json(3123456789, time_updated=1700001000),
        )

    receipt_a = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="hook_a_user"),
        temp_root=tmp_path / "rt_http_exc_a",
        payload_sha256=candidate_state.payload_sha256,
        package_version=candidate_state.package_version,
        runner=_ok_runner,
        clock=lambda: 1700001000.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=_hook_a_fail_transport,
    )
    assert hook_a_calls == 2
    assert receipt_a.ok is True
    assert receipt_a.smoke_probe is not None
    assert receipt_a.smoke_probe.status == "verified"
    assert receipt_a.smoke_probe.pre_time_updated is None

    # 2. Hook B raises HTTPException on all attempts in warn-only -> ok=True & ledger advances
    hook_b_calls = 0

    def _hook_b_fail_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal hook_b_calls
        _ = (url, body, headers, timeout_seconds)
        hook_b_calls += 1
        if hook_b_calls == 1:
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_steam_api_item_json(3123456789, time_updated=1700000500),
            )
        raise exc_factory()

    receipt_b = run_steamcmd_publish(
        steamcmd_executable=fake_steamcmd,
        vdf_path=vdf_path,
        edition="summer",
        publishedfileid=3123456789,
        auth_mode="cached_login",
        credentials=SteamCmdCredentials(username="hook_b_user"),
        temp_root=tmp_path / "rt_http_exc_b",
        payload_sha256=candidate_state.payload_sha256,
        package_version=candidate_state.package_version,
        runner=_ok_runner,
        clock=lambda: 1700001000.0,
        sleeper=lambda _: None,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=_hook_b_fail_transport,
    )
    assert hook_b_calls == 6  # 1 pre + 5 post
    assert receipt_b.ok is True
    assert receipt_b.smoke_probe is not None
    assert receipt_b.smoke_probe.status == "api_error"
    assert receipt_b.smoke_probe.verified is False
    assert receipt_b.smoke_probe.attempts == 5

    fin = finalize_published_ledger(
        existing_ledger,
        {"summer": candidate_state},
        [receipt_b],
        changed_editions=["summer"],
    )
    assert fin.advanced_editions == ["summer"]
    assert fin.failed_editions == []
    assert fin.ledger.editions["summer"] == candidate_state


def test_steamcmd_publish_receipt_rejects_mismatched_smoke_probe_publishedfileid(
    tmp_path: Path,
) -> None:
    """WR-04: SteamCmdPublishReceipt enforces smoke_probe.publishedfileid parity."""
    from ets2_realism.publish.smoke_probe import SmokeProbeResult

    mismatched_probe = SmokeProbeResult(
        publishedfileid=3999999999,
        status="verified",
        verified=True,
        strict=True,
        pre_time_updated=1700000000,
        post_time_updated=1700000100,
        attempts=1,
        http_status=200,
        steam_result=1,
    )

    with pytest.raises(ValidationError, match="publishedfileid"):
        SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="cached_login",
            layout="dir",
            publishedfileid=3123456789,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            smoke_probe=mismatched_probe,
        )

    # Also rejected for ok=False receipts and JSON deserialization via load_publish_receipt()
    with pytest.raises(ValidationError, match="publishedfileid"):
        SteamCmdPublishReceipt(
            edition="winter",
            auth_mode="cached_login",
            layout="dir",
            publishedfileid=3123456789,
            ok=False,
            exit_code=1,
            bootstrap_exit_code=0,
            success_confirmed=False,
            publishedfileid_confirmed=False,
            vdf_publishedfileid_matched=True,
            smoke_probe=SmokeProbeResult(
                publishedfileid=3999999999,
                status="skipped",
                verified=False,
                strict=False,
                attempts=0,
            ),
        )

    tampered_path = tmp_path / "tampered_receipt.json"
    tampered_path.write_bytes(
        b"{\n"
        b'  "auth_failure_reason": null,\n'
        b'  "auth_mode": "cached_login",\n'
        b'  "bootstrap_exit_code": 0,\n'
        b'  "diagnostics": [],\n'
        b'  "edition": "summer",\n'
        b'  "error_summary": null,\n'
        b'  "exit_code": 0,\n'
        b'  "layout": "dir",\n'
        b'  "ok": true,\n'
        b'  "package_version": null,\n'
        b'  "payload_sha256": null,\n'
        b'  "publishedfileid": 3123456789,\n'
        b'  "publishedfileid_confirmed": true,\n'
        b'  "schema_version": 1,\n'
        b'  "smoke_probe": {\n'
        b'    "attempts": 1,\n'
        b'    "detail": null,\n'
        b'    "http_status": 200,\n'
        b'    "post_time_updated": 1700000100,\n'
        b'    "pre_time_updated": 1700000000,\n'
        b'    "publishedfileid": 3999999999,\n'
        b'    "status": "verified",\n'
        b'    "steam_result": 1,\n'
        b'    "strict": true,\n'
        b'    "verified": true\n'
        b"  },\n"
        b'  "success_confirmed": true,\n'
        b'  "vdf_publishedfileid_matched": true\n'
        b"}\n"
    )
    with pytest.raises(ValidationError, match="publishedfileid"):
        load_publish_receipt(tampered_path)


# ---------------------------------------------------------------------------
# Phase 17 (Plan 17-01, PMSYNC-01): Profile-aware VDF staging (profile="promods")
# ---------------------------------------------------------------------------

_PROMODS_SYNTHETIC_GEORGIA_SUI = (
    "country_data : country.data.georgia\n"
    "{\n"
    "\tcountry_id: 245\n"
    '\tname: "Georgia"\n'
    '\tname_localized: "@@georgia@@"\n'
    '\tcountry_code: "GE"\n'
    '\tiso_country_code: "ge"\n'
    "\tpos: (50000, 0, 20000)\n"
    "\tfuel_price: 1.05\n"
    "\tlights_mandatory: false\n"
    "\timperial_units: false\n"
    "\tdriving_tired_offence: true\n"
    "\ttime_zone: 180\n"
    '\ttime_zone_name: "@@tz_eest@@"\n'
    "\tmass_limit_per_axle_count[]: 18000\n"
    "\tmass_limit_per_axle_count[]: 26000\n"
    "\tmass_limit_per_axle_count[]: 36000\n"
    "\tmass_limit_per_axle_count[]: 40000\n"
    "\tmass_limit_per_axle_count[]: 44000\n"
    "}\n"
)


def _clone_as_synthetic_promods_workshop(
    base_core_workshop: Path,
    dest_dir: Path,
) -> Path:
    """Clone a Core Workshop root and add ProMods UK regions[] + synthetic Georgia."""
    workshop_dir = clone_workshop(base_core_workshop, dest_dir)
    country_dir = workshop_dir / "universal" / "def" / "country"
    uk_path = country_dir / "uk.sui"
    uk_text = uk_path.read_text("utf-8")
    insert_idx = uk_text.rfind("}")
    assert insert_idx > 0
    uk_path.write_bytes(
        (
            uk_text[:insert_idx]
            + '\tregions[]: "scotland"\n'
            + '\tregions[]: "wales"\n'
            + uk_text[insert_idx:]
        ).encode()
    )
    (country_dir / "georgia.sui").write_bytes(_PROMODS_SYNTHETIC_GEORGIA_SUI.encode())
    georgia_spd_dir = country_dir / "georgia"
    georgia_spd_dir.mkdir(parents=True, exist_ok=True)
    (georgia_spd_dir / "speed_limits.sii").write_bytes(
        (country_dir / "germany" / "speed_limits.sii").read_bytes()
    )
    return workshop_dir


def test_prepare_steamcmd_upload_promods_profile_dir_and_zip_idempotent(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """PMSYNC-01: profile='promods' validates 0 err/0 warn, emits 4-key VDF, idempotent & safe."""
    source_promods = _clone_as_synthetic_promods_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_promods_summer",
    )
    changenote = "# ProMods Summer Update\n\n- Synced **EU, TGS, ME, MA** fuel prices.\n"

    # 1. Dir layout + repeated idempotency with stale residue cleanup
    staging_dir = tmp_path / "staged_promods_dir"
    vdf_dir = tmp_path / "vdf_dir" / "promods_summer.vdf"
    first_dir = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3846827813,
        source_workshop_dir=source_promods,
        staging_dir=staging_dir,
        vdf_path=vdf_dir,
        changenote_markdown=changenote,
        layout="dir",
        baseline_dir=BASELINE_DIR,
        profile="promods",
    )
    assert first_dir.profile == "promods"
    assert first_dir.layout == "dir"
    assert first_dir.validation_ok is True
    assert first_dir.universal_zip_sha256 is None
    assert not first_dir.vdf_path.is_relative_to(first_dir.contentfolder)

    vdf_dir_bytes_first = vdf_dir.read_bytes()
    vdf_dir_text = vdf_dir_bytes_first.decode("utf-8")
    emitted_keys = [
        match.group(1)
        for line in vdf_dir_text.splitlines()
        if (match := _VDF_KEY_RE.match(line)) is not None
    ]
    assert emitted_keys == ["appid", "publishedfileid", "contentfolder", "changenote"]
    for forbidden in FORBIDDEN_UPDATE_VDF_KEYS:
        assert f'"{forbidden}"' not in vdf_dir_text

    (staging_dir / "stale_residue.tmp").write_bytes(b"stale")
    second_dir = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3846827813,
        source_workshop_dir=source_promods,
        staging_dir=staging_dir,
        vdf_path=vdf_dir,
        changenote_markdown=changenote,
        layout="dir",
        baseline_dir=BASELINE_DIR,
        profile="promods",
    )
    assert second_dir == first_dir
    assert vdf_dir.read_bytes() == vdf_dir_bytes_first
    assert not (staging_dir / "stale_residue.tmp").exists()

    # 2. Zip layout + repeated idempotency with stale residue cleanup
    staging_zip = tmp_path / "staged_promods_zip"
    vdf_zip = tmp_path / "vdf_zip" / "promods_summer_zip.vdf"
    first_zip = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3846827813,
        source_workshop_dir=source_promods,
        staging_dir=staging_zip,
        vdf_path=vdf_zip,
        changenote_markdown=changenote,
        layout="zip",
        baseline_dir=BASELINE_DIR,
        profile="promods",
    )
    assert first_zip.profile == "promods"
    assert first_zip.layout == "zip"
    assert first_zip.staged_file_count == 2
    assert first_zip.universal_zip_sha256 is not None
    vdf_zip_bytes_first = vdf_zip.read_bytes()

    (staging_zip / "stale_zip_residue.tmp").write_bytes(b"stale")
    second_zip = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3846827813,
        source_workshop_dir=source_promods,
        staging_dir=staging_zip,
        vdf_path=vdf_zip,
        changenote_markdown=changenote,
        layout="zip",
        baseline_dir=BASELINE_DIR,
        profile="promods",
    )
    assert second_zip == first_zip
    assert second_zip.universal_zip_sha256 == first_zip.universal_zip_sha256
    assert vdf_zip.read_bytes() == vdf_zip_bytes_first
    assert not (staging_zip / "stale_zip_residue.tmp").exists()

    # 3. Concurrency edge: concurrent calls targeting distinct staging/VDF dirs never collide
    def _stage_worker(item_id: int, tag: str) -> tuple[int, bytes, Path]:
        worker_stage = tmp_path / f"concurrent_stage_{tag}"
        worker_vdf = tmp_path / f"concurrent_vdf_{tag}" / f"{tag}.vdf"
        res = prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=item_id,
            source_workshop_dir=source_promods,
            staging_dir=worker_stage,
            vdf_path=worker_vdf,
            changenote_markdown=f"Concurrent ProMods build {tag}",
            layout="dir",
            baseline_dir=BASELINE_DIR,
            profile="promods",
        )
        assert res.profile == "promods"
        assert not res.vdf_path.is_relative_to(res.contentfolder)
        return res.publishedfileid, worker_vdf.read_bytes(), res.contentfolder

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(_stage_worker, 3846827813, "a")
        fut_b = pool.submit(_stage_worker, 3846828948, "b")
        id_a, bytes_a, content_a = fut_a.result()
        id_b, bytes_b, content_b = fut_b.result()

    assert id_a == 3846827813
    assert id_b == 3846828948
    assert content_a != content_b
    assert parse_vdf_publishedfileid(bytes_a.decode("utf-8")) == 3846827813
    assert parse_vdf_publishedfileid(bytes_b.decode("utf-8")) == 3846828948


def test_prepare_steamcmd_upload_core_profile_rejects_promods_tree_and_invalid_profile(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """PMSYNC-01: default profile='core' rejects ProMods trees; invalid profiles fail fast."""
    source_promods = _clone_as_synthetic_promods_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_promods_rejected",
    )

    with pytest.raises(ValueError, match="Offline SCS Validation"):
        prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=3846827813,
            source_workshop_dir=source_promods,
            staging_dir=tmp_path / "staged_core_fail",
            vdf_path=tmp_path / "vdf_fail" / "core_fail.vdf",
            changenote_markdown="ProMods package wrongly staged as core",
            layout="dir",
            baseline_dir=BASELINE_DIR,
        )

    with pytest.raises(ValueError, match="Unsupported package profile"):
        prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=3846827813,
            source_workshop_dir=source_promods,
            staging_dir=tmp_path / "staged_bad_profile",
            vdf_path=tmp_path / "vdf_bad" / "bad_profile.vdf",
            changenote_markdown="Invalid profile string",
            layout="dir",
            baseline_dir=BASELINE_DIR,
            profile=cast(Any, "invalid_profile"),
        )

    with pytest.raises(ValueError, match="Unsupported package profile"):
        prepare_steamcmd_upload(
            edition="summer",
            publishedfileid=3846827813,
            source_workshop_dir=source_promods,
            staging_dir=tmp_path / "staged_non_str_profile",
            vdf_path=tmp_path / "vdf_non_str" / "non_str.vdf",
            changenote_markdown="Non-string profile",
            layout="dir",
            baseline_dir=BASELINE_DIR,
            profile=cast(Any, 123),
        )

    # Confirm default profile on Core package records profile == "core".
    core_source = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "source_core_ok",
    )
    core_prepared = prepare_steamcmd_upload(
        edition="summer",
        publishedfileid=3123456789,
        source_workshop_dir=core_source,
        staging_dir=tmp_path / "staged_core_ok",
        vdf_path=tmp_path / "vdf_core_ok" / "core.vdf",
        changenote_markdown="Core package default profile check",
        layout="dir",
        baseline_dir=BASELINE_DIR,
    )
    assert core_prepared.profile == "core"
    assert core_prepared.validation_ok is True


def test_cli_publish_steamcmd_prep_profile_flag(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """PMSYNC-01 (D-03): CLI publish steamcmd-prep exposes --profile {core,promods}."""
    import json

    from ets2_realism.cli import main

    source_promods = _clone_as_synthetic_promods_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "cli_promods_src",
    )
    changelog_path = tmp_path / "PROMODS_CHANGELOG.md"
    changelog_path.write_text("# ProMods Summer\n\n- Updated fuel prices.\n", encoding="utf-8")

    # --profile promods succeeds with JSON output recording profile == "promods"
    vdf_promods = tmp_path / "vdf_cli" / "promods_summer.vdf"
    rc_pm = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "promods",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_pm_json"),
            "--vdf-out",
            str(vdf_promods),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--json",
        ]
    )
    cap_pm = capsys.readouterr()
    assert rc_pm == 0, cap_pm.err
    payload = json.loads(cap_pm.out)
    assert payload["profile"] == "promods"
    assert payload["publishedfileid"] == 3846827813
    assert payload["validation_ok"] is True

    # Non-JSON text output also includes profile=promods
    rc_text = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "promods",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_pm_text"),
            "--vdf-out",
            str(tmp_path / "vdf_cli" / "promods_text.vdf"),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
        ]
    )
    cap_text = capsys.readouterr()
    assert rc_text == 0, cap_text.err
    assert "profile=promods" in cap_text.out

    # Default --profile core rejects the ProMods tree with exit code 1
    rc_default_core = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_core_reject"),
            "--vdf-out",
            str(tmp_path / "vdf_cli" / "core_reject.vdf"),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
        ]
    )
    cap_reject = capsys.readouterr()
    assert rc_default_core == 1
    assert "Offline SCS Validation" in cap_reject.err


def test_cli_publish_steamcmd_prep_profile_core_zip_out_and_invalid_choice(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """PMSYNC-01 (D-03): verify explicit --profile core/promods, --layout zip, --out, bad choice."""
    import json

    from ets2_realism.cli import main

    source_core = clone_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "cli_core_src",
    )
    source_promods = _clone_as_synthetic_promods_workshop(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "cli_promods_zip_src",
    )
    changelog_path = tmp_path / "CHANGELOG.md"
    changelog_path.write_text("# Update\n\n- Weekly fuel sync.\n", encoding="utf-8")

    # 1. Explicit --profile core succeeds on Core tree (JSON + text)
    out_core_json = tmp_path / "core_prep.json"
    rc_core = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "core",
            "--publishedfileid",
            "3123456789",
            "--source-dir",
            str(source_core),
            "--staging-dir",
            str(tmp_path / "stage_core_explicit"),
            "--vdf-out",
            str(tmp_path / "vdf_core" / "core.vdf"),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--out",
            str(out_core_json),
            "--json",
        ]
    )
    cap_core = capsys.readouterr()
    assert rc_core == 0, cap_core.err
    core_payload = json.loads(out_core_json.read_text("utf-8"))
    assert core_payload["profile"] == "core"
    assert core_payload["validation_ok"] is True

    # 2. Explicit --profile core rejects ProMods tree with exit 1
    rc_core_on_pm = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "core",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_core_on_pm"),
            "--vdf-out",
            str(tmp_path / "vdf_core_on_pm" / "pm.vdf"),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
        ]
    )
    cap_core_on_pm = capsys.readouterr()
    assert rc_core_on_pm == 1
    assert "Offline SCS Validation" in cap_core_on_pm.err

    # 3. --profile promods with --layout zip succeeds and records profile="promods"
    out_pm_zip_json = tmp_path / "pm_zip_prep.json"
    rc_pm_zip = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "promods",
            "--layout",
            "zip",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_pm_zip"),
            "--vdf-out",
            str(tmp_path / "vdf_pm_zip" / "pm_zip.vdf"),
            "--changelog",
            str(changelog_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--out",
            str(out_pm_zip_json),
            "--json",
        ]
    )
    cap_pm_zip = capsys.readouterr()
    assert rc_pm_zip == 0, cap_pm_zip.err
    pm_zip_payload = json.loads(out_pm_zip_json.read_text("utf-8"))
    assert pm_zip_payload["profile"] == "promods"
    assert pm_zip_payload["layout"] == "zip"
    assert pm_zip_payload["staged_file_count"] == 2
    assert pm_zip_payload["universal_zip_sha256"] is not None

    # 4. Unsupported --profile choice is rejected by argparse with exit code 2
    rc_invalid_choice = main(
        [
            "publish",
            "steamcmd-prep",
            "--edition",
            "summer",
            "--profile",
            "combo",
            "--publishedfileid",
            "3846827813",
            "--source-dir",
            str(source_promods),
            "--staging-dir",
            str(tmp_path / "stage_invalid"),
            "--vdf-out",
            str(tmp_path / "vdf_invalid" / "invalid.vdf"),
            "--changelog",
            str(changelog_path),
        ]
    )
    cap_invalid_choice = capsys.readouterr()
    assert rc_invalid_choice == 2
    assert "invalid choice" in cap_invalid_choice.err
