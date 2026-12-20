"""Offline TDD unit and integration tests for Steam Guard TOTP and 4-key SteamCMD VDF prep."""

from __future__ import annotations

import ast
import concurrent.futures
import hashlib
import math
import re
import zipfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish import totp as totp_module
from ets2_realism.publish import vdf as vdf_module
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
    plain, truncated = format_plain_text_changenote(sample_md, edition="summer")
    assert truncated is False
    assert "#" not in plain
    assert "`" not in plain
    assert "**" not in plain
    assert "__" not in plain
    assert "Release Notes (https://example.com/notes)" in plain
    assert "- DE (germany): petrol_95 and tier3_curated_baseline" in plain
    assert "- Updated € / ö prices" in plain
    assert "\n\n\n" not in plain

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
    """Reject negative, NaN, and Inf timestamps as well as out-of-range thresholds."""
    seed_b64 = "MTIzNDU2Nzg5MDEyMzQ1Njc4OTA="
    for bad_ts in (-1.0, -0.001, math.nan, math.inf, -math.inf):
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
    import os
    import stat
    import subprocess
    from collections.abc import Mapping, Sequence

    from ets2_realism.publish.steamcmd import (
        SteamCmdCredentials,
        run_steamcmd_publish,
        serialize_receipt_bytes,
    )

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
