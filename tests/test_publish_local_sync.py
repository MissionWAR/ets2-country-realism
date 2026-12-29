"""Offline unit, CLI, AST purity, and Windows launcher tests for publish local-sync."""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import zlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

import pytest

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish.ledger import (
    PublishedEditionState,
    PublishedLedger,
    compute_workshop_canonical_sha256,
    load_published_ledger,
    write_published_ledger,
)
from ets2_realism.publish.release import EditionReleaseResult, PhaseAReleaseSummary
from ets2_realism.registry.models import Season
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError
from tests._fixtures import (
    BASELINE_DIR,
    LOCK_PATH,
    REPO_ROOT,
    SESSION_PACKAGE_VERSION,
    clone_workshop,
)


def _clean_fetch_summary_payload(*, ok: bool = True, eu_tier1: int = 8) -> dict[str, object]:
    return {
        "ok": ok,
        "eu_tier1_feeds_succeeded": eu_tier1,
        "eu_tier1_feeds_failed": 0,
        "global_tier1_feeds_succeeded": 3,
        "global_tier1_feeds_failed": 0,
        "tier2_feeds_succeeded": 4,
        "tier2_feeds_failed": 0,
        "countries_updated": 36,
        "countries_fallback": 0,
        "provider_statuses": [
            {"provider": "ec_weekly_oil_bulletin", "ok": True},
        ],
        "alerts": [],
    }


def _stage_fake_bundle(
    bundle_dir: Path,
    session_core_editions: Mapping[str, BuiltEditionPaths],
    *,
    nested_dist: bool = True,
    fetch_payload: Mapping[str, object] | None = None,
    include_prices_lock: bool = True,
    corrupt_summer_manifest: bool = False,
) -> tuple[Path, PhaseAReleaseSummary]:
    """Create a realistic offline Phase A release bundle in dist/ or direct root layout."""
    root = bundle_dir / "dist" if nested_dist else bundle_dir
    workshop_root = root / "workshop"
    changelogs_dir = root / "changelogs" if nested_dist else root
    changelogs_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir = root / "snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)

    editions_map: dict[Season, EditionReleaseResult] = {}
    for edition in ("summer", "winter"):
        ed_key: Season = edition
        built = session_core_editions[edition]
        ws_dst = workshop_root / edition
        clone_workshop(built.workshop_dir, ws_dst)
        if corrupt_summer_manifest and edition == "summer":
            manifest_path = ws_dst / "universal" / "manifest.sii"
            manifest_path.write_text("CORRUPT_NOT_SIINUNIT\n", encoding="utf-8")
            canonical_sha = "a" * 64
        else:
            canonical_sha = compute_workshop_canonical_sha256(ws_dst)

        snap_path = snapshots_dir / f"realism-snapshot-{edition}.json"
        snap_bytes = f'{{"edition": "{edition}"}}\n'.encode()
        snap_path.write_bytes(snap_bytes)
        snap_sha = hashlib.sha256(snap_bytes).hexdigest()

        cl_path = changelogs_dir / f"CHANGELOG_{edition.upper()}.md"
        cl_path.write_text(
            f"# ETS2 Country Realism ({edition.capitalize()}) {SESSION_PACKAGE_VERSION}\n\n"
            f"- Weekly sync update for {edition}.\n",
            encoding="utf-8",
            newline="\n",
        )

        candidate = PublishedEditionState(
            anchor_date="2026-11-20",
            baseline_game_version="1.62.3.3s",
            country_count=36,
            file_count=built.workshop_file_count,
            package_version=SESSION_PACKAGE_VERSION,
            payload_sha256=canonical_sha,
            snapshot_sha256=snap_sha,
        )
        editions_map[ed_key] = EditionReleaseResult(
            edition=ed_key,
            changed=True,
            snapshot_changed=True,
            package_version=SESSION_PACKAGE_VERSION,
            previous_package_version=None,
            payload_sha256=canonical_sha,
            snapshot_sha256=snap_sha,
            workshop_dir=Path(f"dist/workshop/{edition}"),
            local_zip_path=Path(f"dist/local/ETS2_Country_Realism_Core_{edition.capitalize()}.zip"),
            snapshot_path=Path(f"dist/snapshots/realism-snapshot-{edition}.json"),
            changelog_path=Path(f"CHANGELOG_{edition.upper()}.md"),
            validation_ok=True,
            candidate_state=candidate,
        )

    summary = PhaseAReleaseSummary(
        build_date="2026-11-20",
        force_run=False,
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=True,
        changed_editions=["summer", "winter"],
        editions=editions_map,
    )
    (root / "release_summary.json").write_text(
        json.dumps(summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    effective_fetch = (
        dict(fetch_payload) if fetch_payload is not None else _clean_fetch_summary_payload()
    )
    (root / "fetch_summary.json").write_text(
        json.dumps(effective_fetch, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    if include_prices_lock:
        (root / "prices.lock.json").write_bytes(LOCK_PATH.read_bytes())

    return bundle_dir, summary


def test_tracer_local_workshop_sync_bundle_dir_partial_failure_and_idempotent_skip(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """Tracer: --bundle-dir partial failure promotes Summer only, then idempotent retry."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, release_summary = _stage_fake_bundle(
        tmp_path / "bundle_dist",
        session_core_editions,
        nested_dist=True,
    )
    steamcmd_dir = tmp_path / "steamcmd_bin"
    steamcmd_dir.mkdir(parents=True, exist_ok=True)
    steamcmd_exe = steamcmd_dir / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    state_path = tmp_path / "repo" / "state" / "published.json"
    prices_lock_out = tmp_path / "repo" / "state" / "prices.lock.json"
    changelogs_out = tmp_path / "repo"
    receipts_dir = tmp_path / "receipts"
    write_published_ledger(PublishedLedger(), state_path)

    winter_fail_first = {"fail": True}
    calls: list[tuple[list[str], str | None]] = []

    def fake_runner(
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
        cmd = list(args)
        cwd_str = str(cwd) if cwd is not None else None
        calls.append((cmd, cwd_str))
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        runscript_path = Path(cmd[cmd.index("+runscript") + 1])
        script_text = runscript_path.read_text("utf-8")
        assert 'login "local_maintainer"' in script_text
        if "workshop-summer.vdf" in script_text:
            return subprocess.CompletedProcess(
                cmd,
                0,
                "Logging in user 'local_maintainer'\n"
                "Logged in OK\n"
                "Preparing update...\n"
                "Workshop item 3111111111\n"
                "Committing update...Success.\n",
                "",
            )
        if "workshop-winter.vdf" in script_text:
            if winter_fail_first["fail"]:
                return subprocess.CompletedProcess(
                    cmd,
                    5,
                    "Logging in user 'local_maintainer'\nNo cached credentials found\n",
                    "",
                )
            return subprocess.CompletedProcess(
                cmd,
                0,
                "Logging in user 'local_maintainer'\n"
                "Logged in OK\n"
                "Workshop item 3222222222\n"
                "Committing update...Success.\n",
                "",
            )
        raise AssertionError(f"Unexpected runner command: {cmd}")

    # Run 1: Summer succeeds, Winter fails -> sequential continuation, selective local promotion
    res1 = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=changelogs_out,
        receipts_dir=receipts_dir,
        baseline_dir=BASELINE_DIR,
        temp_root=tmp_path / "temp_run1",
        runner=fake_runner,
    )
    assert res1.ok is False
    assert res1.exit_code == 1
    assert res1.gate_report is not None
    assert res1.gate_report.allow is True
    assert res1.editions["summer"].status == "uploaded"
    assert res1.editions["summer"].receipt is not None
    assert res1.editions["summer"].receipt.auth_mode == "cached_login"
    assert res1.editions["winter"].status == "failed"
    assert res1.editions["winter"].receipt is not None
    assert res1.editions["winter"].receipt.auth_failure_reason == "cached_credentials_missing"
    assert res1.prices_lock_updated is True
    assert prices_lock_out.is_file()
    assert (receipts_dir / "summer-receipt.json").is_file()
    assert (receipts_dir / "winter-receipt.json").is_file()
    assert (changelogs_out / "CHANGELOG_SUMMER.md").is_file()
    assert not (changelogs_out / "CHANGELOG_WINTER.md").exists()

    # Verify working_dir=steamcmd_exe.parent was passed on every SteamCMD call
    assert len(calls) == 4
    assert all(cwd_val == str(steamcmd_dir) for _, cwd_val in calls)

    ledger1 = load_published_ledger(state_path)
    assert set(ledger1.editions.keys()) == {"summer"}
    assert (
        ledger1.editions["summer"].payload_sha256
        == release_summary.editions["summer"].payload_sha256
    )

    # Run 2: Summer is skipped idempotently, Winter retries and succeeds
    calls.clear()
    winter_fail_first["fail"] = False
    res2 = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=changelogs_out,
        receipts_dir=receipts_dir,
        baseline_dir=BASELINE_DIR,
        temp_root=tmp_path / "temp_run2",
        runner=fake_runner,
    )
    assert res2.ok is True
    assert res2.exit_code == 0
    assert res2.editions["summer"].status == "skipped_unchanged"
    assert res2.editions["winter"].status == "uploaded"
    assert len(calls) == 2  # Winter bootstrap + Winter runscript only
    assert (changelogs_out / "CHANGELOG_WINTER.md").is_file()
    ledger2 = load_published_ledger(state_path)
    assert set(ledger2.editions.keys()) == {"summer", "winter"}

    # Run 3: Both already synced -> idempotent skip with 0 SteamCMD calls unless force=True
    calls.clear()
    res3 = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=changelogs_out,
        baseline_dir=BASELINE_DIR,
        temp_root=tmp_path / "temp_run3",
        runner=fake_runner,
    )
    assert res3.ok is True
    assert res3.exit_code == 0
    assert res3.editions["summer"].status == "skipped_unchanged"
    assert res3.editions["winter"].status == "skipped_unchanged"
    assert calls == []

    # Run 4: force=True bypasses idempotent SHA-256 skip
    res4 = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=changelogs_out,
        baseline_dir=BASELINE_DIR,
        force=True,
        temp_root=tmp_path / "temp_run4",
        runner=fake_runner,
    )
    assert res4.ok is True
    assert res4.editions["summer"].status == "uploaded"
    assert res4.editions["winter"].status == "uploaded"
    assert len(calls) == 4


def test_local_workshop_sync_gh_download_and_root_layout_and_gh_failures(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """Verify gh run list/download with root bundle layout and actionable gh auth login errors."""
    from ets2_realism.publish.local_sync import (
        DEFAULT_PHASE_A_ARTIFACT_NAME,
        DEFAULT_PHASE_A_BRANCH,
        DEFAULT_PHASE_A_WORKFLOW,
        run_local_workshop_sync,
    )

    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    recorded_gh_cmds: list[list[str]] = []

    def fake_gh_and_steam_runner(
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
        cmd = list(args)
        if cmd[0] == "gh":
            recorded_gh_cmds.append(cmd)
            if cmd[1:3] == ["run", "list"]:
                payload = json.dumps(
                    [
                        {
                            "databaseId": 987654321,
                            "headSha": "deadbeef" * 5,
                            "url": "https://github.com/MissionWAR/ETS2-Country-Realism/actions/runs/987654321",
                        }
                    ]
                )
                return subprocess.CompletedProcess(cmd, 0, payload, "")
            if cmd[1:3] == ["run", "download"]:
                dl_dir = Path(cmd[cmd.index("--dir") + 1])
                _stage_fake_bundle(dl_dir, session_core_editions, nested_dist=False)
                return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        if "+runscript" in cmd:
            return subprocess.CompletedProcess(
                cmd,
                0,
                "Logged in OK\nWorkshop item 3111111111\nCommitting update...Success.\n",
                "",
            )
        raise AssertionError(f"Unexpected cmd: {cmd}")

    res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=None,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path,
        baseline_dir=BASELINE_DIR,
        temp_root=tmp_path / "tmp_gh",
        runner=fake_gh_and_steam_runner,
    )
    assert res.ok is True
    assert res.exit_code == 0
    assert res.downloaded_run_id == 987654321
    assert res.editions["summer"].status == "uploaded"
    assert res.editions["winter"].status == "skipped_not_targeted"
    assert len(recorded_gh_cmds) == 2
    assert recorded_gh_cmds[0][:9] == [
        "gh",
        "run",
        "list",
        "--workflow",
        DEFAULT_PHASE_A_WORKFLOW,
        "--branch",
        DEFAULT_PHASE_A_BRANCH,
        "--status",
        "success",
    ]
    assert DEFAULT_PHASE_A_ARTIFACT_NAME in recorded_gh_cmds[1]

    # Explicit custom branch override is forwarded to `gh run list --branch`
    recorded_gh_cmds.clear()
    res_custom_branch = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=None,
        branch="release/staging",
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path,
        baseline_dir=BASELINE_DIR,
        force=True,
        temp_root=tmp_path / "tmp_gh_custom_branch",
        runner=fake_gh_and_steam_runner,
    )
    assert res_custom_branch.ok is True
    assert recorded_gh_cmds[0][5:7] == ["--branch", "release/staging"]

    # Blank or flag-like branch names are rejected up front
    for bad_branch in ("", "   ", "--all"):
        with pytest.raises(ValueError, match="Invalid Git branch filter"):
            run_local_workshop_sync(
                steamcmd_executable=steamcmd_exe,
                steam_username="local_maintainer",
                summer_item_id=3111111111,
                target_edition="summer",
                bundle_dir=None,
                branch=bad_branch,
                state_path=state_path,
                baseline_dir=BASELINE_DIR,
                runner=fake_gh_and_steam_runner,
            )

    # gh run list failure produces actionable gh auth login guidance
    def failing_gh_runner(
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
        return subprocess.CompletedProcess(list(args), 1, "", "not logged into any GitHub hosts")

    with pytest.raises(ValueError, match="gh auth login"):
        run_local_workshop_sync(
            steamcmd_executable=steamcmd_exe,
            steam_username="local_maintainer",
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=None,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            runner=failing_gh_runner,
        )

    # gh run list empty [] also raises actionable error
    def empty_gh_runner(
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
        return subprocess.CompletedProcess(list(args), 0, "[]", "")

    with pytest.raises(ValueError, match="gh auth login"):
        run_local_workshop_sync(
            steamcmd_executable=steamcmd_exe,
            steam_username="local_maintainer",
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=None,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            runner=empty_gh_runner,
        )


def test_local_sync_forwards_repo_root_cwd_to_gh_and_omits_when_none(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """14 IN-03: forward repo_root cwd to both gh calls and omit cwd when repo_root is None."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)
    explicit_repo_root = tmp_path / "custom_repo_root"
    explicit_repo_root.mkdir(parents=True, exist_ok=True)

    recorded_gh_calls: list[tuple[list[str], str | Path | None]] = []

    def recording_gh_runner(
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
        cmd = list(args)
        assert cmd[0] == "gh"
        recorded_gh_calls.append((cmd, cwd))
        if cmd[1:3] == ["run", "list"]:
            payload = json.dumps(
                [
                    {
                        "databaseId": 123456789,
                        "headSha": "cafebabe" * 5,
                        "url": "https://github.com/MissionWAR/ETS2-Country-Realism/actions/runs/123456789",
                    }
                ]
            )
            return subprocess.CompletedProcess(cmd, 0, payload, "")
        if cmd[1:3] == ["run", "download"]:
            dl_dir = Path(cmd[cmd.index("--dir") + 1])
            _stage_fake_bundle(dl_dir, session_core_editions, nested_dist=True)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        raise AssertionError(f"Unexpected cmd: {cmd}")

    # 1. Explicit repo_root forwards resolved cwd to both `gh run list` and `gh run download`
    res_with_root = run_local_workshop_sync(
        bundle_dir=None,
        target_edition="summer",
        state_path=state_path,
        repo_root=explicit_repo_root,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        temp_root=tmp_path / "tmp_gh_cwd_explicit",
        runner=recording_gh_runner,
    )
    assert res_with_root.ok is True
    assert res_with_root.downloaded_run_id == 123456789
    assert len(recorded_gh_calls) == 2
    assert recorded_gh_calls[0][0][:3] == ["gh", "run", "list"]
    assert recorded_gh_calls[1][0][:3] == ["gh", "run", "download"]
    expected_cwd = str(explicit_repo_root.resolve())
    assert recorded_gh_calls[0][1] == expected_cwd
    assert recorded_gh_calls[1][1] == expected_cwd

    # 2. repo_root=None omits cwd (compatible with legacy SubprocessRunner without cwd param)
    recorded_gh_calls.clear()
    res_without_root = run_local_workshop_sync(
        bundle_dir=None,
        target_edition="summer",
        state_path=state_path,
        repo_root=None,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        temp_root=tmp_path / "tmp_gh_cwd_none",
        runner=recording_gh_runner,
    )
    assert res_without_root.ok is True
    assert len(recorded_gh_calls) == 2
    assert recorded_gh_calls[0][1] is None
    assert recorded_gh_calls[1][1] is None

    legacy_gh_cmds: list[list[str]] = []

    def legacy_runner_no_cwd(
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
        cmd = list(args)
        legacy_gh_cmds.append(cmd)
        if cmd[1:3] == ["run", "list"]:
            return subprocess.CompletedProcess(cmd, 0, json.dumps([{"databaseId": 222222}]), "")
        if cmd[1:3] == ["run", "download"]:
            dl_dir = Path(cmd[cmd.index("--dir") + 1])
            _stage_fake_bundle(dl_dir, session_core_editions, nested_dist=True)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        raise AssertionError(f"Unexpected cmd: {cmd}")

    res_legacy = run_local_workshop_sync(
        bundle_dir=None,
        target_edition="summer",
        state_path=state_path,
        repo_root=None,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        temp_root=tmp_path / "tmp_gh_legacy",
        runner=legacy_runner_no_cwd,
    )
    assert res_legacy.ok is True
    assert len(legacy_gh_cmds) == 2


def test_local_sync_reads_fetch_summary_strictly_once_and_rejects_bom(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """D-05: run_local_workshop_sync reads fetch_summary.json strictly once and rejects BOM."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "single_read_bundle",
        session_core_editions,
        nested_dist=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    fetch_summary_path = (bundle_dir / "dist" / "fetch_summary.json").resolve()
    orig_read_bytes = Path.read_bytes
    orig_read_text = Path.read_text
    read_bytes_count = 0
    read_text_count = 0

    def spy_read_bytes(self: Path) -> bytes:
        nonlocal read_bytes_count
        if self.resolve() == fetch_summary_path:
            read_bytes_count += 1
        return orig_read_bytes(self)

    def spy_read_text(
        self: Path,
        encoding: str | None = None,
        errors: str | None = None,
    ) -> str:
        nonlocal read_text_count
        if self.resolve() == fetch_summary_path:
            read_text_count += 1
        return orig_read_text(self, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_bytes", spy_read_bytes)
    monkeypatch.setattr(Path, "read_text", spy_read_text)

    res = run_local_workshop_sync(
        bundle_dir=bundle_dir,
        target_edition="summer",
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    assert res.ok is True
    assert read_bytes_count == 1
    assert read_text_count == 0

    # UTF-8 BOM-prefixed fetch_summary.json still fails closed
    monkeypatch.undo()
    fetch_summary_path.write_bytes(b"\xef\xbb\xbf" + fetch_summary_path.read_bytes())
    with pytest.raises(ValueError, match="BOM"):
        run_local_workshop_sync(
            bundle_dir=bundle_dir,
            target_edition="summer",
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
        )


def test_local_workshop_sync_gate_block_and_non_bypassable_validator_and_dry_run(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """Verify gate exit 2 blocks zero-mutation, validator is non-bypassable, and dry_run is safe."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    # 1. Core anomaly gate block -> exit 2, zero SteamCMD/ledger/git mutations
    blocked_bundle, _ = _stage_fake_bundle(
        tmp_path / "blocked_bundle",
        session_core_editions,
        nested_dist=True,
        fetch_payload=_clean_fetch_summary_payload(ok=False, eu_tier1=0),
    )
    state_path = tmp_path / "state_blocked" / "published.json"
    prices_out = tmp_path / "state_blocked" / "prices.lock.json"
    write_published_ledger(PublishedLedger(), state_path)
    before_ledger = state_path.read_bytes()

    invoked: list[list[str]] = []

    def tracking_runner(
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
        invoked.append(list(args))
        return subprocess.CompletedProcess(list(args), 0, "", "")

    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    blocked_res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=blocked_bundle,
        state_path=state_path,
        prices_lock_out_path=prices_out,
        changelogs_out_dir=tmp_path / "blocked_cl",
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        runner=tracking_runner,
    )
    assert blocked_res.ok is False
    assert blocked_res.exit_code == 2
    assert blocked_res.gate_report is not None
    assert blocked_res.gate_report.allow is False
    assert invoked == []
    assert state_path.read_bytes() == before_ledger
    assert not prices_out.exists()
    assert not (tmp_path / "blocked_cl" / "CHANGELOG_SUMMER.md").exists()

    # 2. Fresh local Offline SCS Validator error is NEVER bypassed by allow_core_anomalies=True
    corrupt_bundle, _ = _stage_fake_bundle(
        tmp_path / "corrupt_bundle",
        session_core_editions,
        nested_dist=True,
        corrupt_summer_manifest=True,
    )
    corrupt_res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=corrupt_bundle,
        state_path=state_path,
        prices_lock_out_path=prices_out,
        baseline_dir=BASELINE_DIR,
        allow_core_anomalies=True,
        runner=tracking_runner,
    )
    assert corrupt_res.ok is False
    assert corrupt_res.exit_code == 2
    assert corrupt_res.gate_report is not None
    assert corrupt_res.gate_report.allow is False
    assert invoked == []

    # 3. dry_run=True runs validation, gate, and staging prep with zero SteamCMD or file writes
    clean_bundle, _ = _stage_fake_bundle(
        tmp_path / "clean_bundle",
        session_core_editions,
        nested_dist=True,
    )
    dry_res = run_local_workshop_sync(
        steamcmd_executable=None,
        steam_username=None,
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=clean_bundle,
        state_path=state_path,
        prices_lock_out_path=prices_out,
        changelogs_out_dir=tmp_path / "dry_cl",
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        git_commit=True,
        runner=tracking_runner,
    )
    assert dry_res.ok is True
    assert dry_res.exit_code == 0
    assert dry_res.dry_run is True
    assert dry_res.editions["summer"].status == "dry_run_prepared"
    assert dry_res.editions["winter"].status == "dry_run_prepared"
    assert dry_res.finalization is None
    assert dry_res.prices_lock_updated is False
    assert dry_res.git_committed is False
    assert invoked == []
    assert state_path.read_bytes() == before_ledger
    assert not prices_out.exists()
    assert not (tmp_path / "dry_cl" / "CHANGELOG_SUMMER.md").exists()


def test_local_workshop_sync_opt_in_git_commit_push_allowlist_and_never_force(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """Verify --git-push requires --git-commit, stages only allowlisted files, never --force."""
    from ets2_realism.publish.local_sync import (
        LOCAL_SYNC_ALLOWLISTED_GIT_FILES,
        run_local_workshop_sync,
    )

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "git_bundle",
        session_core_editions,
        nested_dist=True,
    )
    repo_root = tmp_path / "repo"
    state_path = repo_root / "state" / "published.json"
    prices_lock_out = repo_root / "state" / "prices.lock.json"
    write_published_ledger(PublishedLedger(), state_path)
    (repo_root / "UNRELATED.txt").write_text("do not stage\n", encoding="utf-8")
    (repo_root / "CHANGELOG_WINTER.md").write_text("unrelated winter edit\n", encoding="utf-8")

    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    with pytest.raises(ValueError, match=r"git_push.*git_commit|git_commit"):
        run_local_workshop_sync(
            steamcmd_executable=steamcmd_exe,
            steam_username="local_maintainer",
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=bundle_dir,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            git_commit=False,
            git_push=True,
        )

    git_cmds: list[list[str]] = []
    staged_dirty = {"dirty": True}

    def git_and_steam_runner(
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
        cmd = list(args)
        if cmd[0] == "git":
            git_cmds.append(cmd)
            if cmd[1:4] == ["diff", "--cached", "--quiet"]:
                return subprocess.CompletedProcess(cmd, 1 if staged_dirty["dirty"] else 0, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        return subprocess.CompletedProcess(
            cmd,
            0,
            "Logged in OK\nWorkshop item 3111111111\nCommitting update...Success.\n",
            "",
        )

    res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        runner=git_and_steam_runner,
    )
    assert res.ok is True
    assert res.git_committed is True
    assert res.git_pushed is True

    add_cmd = git_cmds[0]
    assert add_cmd[:3] == ["git", "add", "--"]
    staged_files = set(add_cmd[3:])
    assert staged_files <= set(LOCAL_SYNC_ALLOWLISTED_GIT_FILES)
    assert "UNRELATED.txt" not in staged_files
    assert "CHANGELOG_WINTER.md" not in staged_files
    assert "state/published.json" in staged_files
    assert "state/prices.lock.json" in staged_files
    assert "CHANGELOG_SUMMER.md" in staged_files

    assert git_cmds[1] == ["git", "diff", "--cached", "--quiet"]
    assert git_cmds[2][:2] == ["git", "commit"]
    assert git_cmds[3] == ["git", "push"]
    for cmd in git_cmds:
        assert "--force" not in cmd
        assert "-f" not in cmd

    # No-op run (no updated files) skips git entirely
    git_cmds.clear()
    res_noop = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        runner=git_and_steam_runner,
    )
    assert res_noop.ok is True
    assert res_noop.git_committed is False
    assert res_noop.git_pushed is False
    assert git_cmds == []

    # Clean staged diff (rc == 0) when a file was updated skips commit & push cleanly
    git_cmds.clear()
    prices_lock_out.write_bytes(b"{}\n")
    staged_dirty["dirty"] = False
    res_clean = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        runner=git_and_steam_runner,
    )
    assert res_clean.ok is True
    assert res_clean.prices_lock_updated is True
    assert res_clean.git_committed is False
    assert res_clean.git_pushed is False
    assert len(git_cmds) == 2
    assert git_cmds[0] == ["git", "add", "--", "state/prices.lock.json"]
    assert git_cmds[1] == ["git", "diff", "--cached", "--quiet"]


def test_local_sync_domain_ast_purity_and_serialization(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """Enforce zero print()/logging/forbidden imports in publish/local_sync.py + renderers."""
    from ets2_realism.publish.local_sync import (
        render_local_sync_summary_text,
        run_local_workshop_sync,
        serialize_local_sync_summary_bytes,
    )

    local_sync_src = REPO_ROOT / "src" / "ets2_realism" / "publish" / "local_sync.py"
    assert local_sync_src.is_file()
    tree = ast.parse(local_sync_src.read_text("utf-8"), filename=str(local_sync_src))

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root not in {"logging", "httpx", "openpyxl"}, (
                    f"Forbidden import {alias.name}"
                )
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            parts = node.module.split(".")
            assert parts[0] not in {"logging", "httpx", "openpyxl"}, (
                f"Forbidden import from {node.module}"
            )
            if parts[0] == "ets2_realism" and len(parts) > 1:
                assert parts[1] not in {"fetch", "merge", "audit", "cli"}, (
                    f"Forbidden DAG import from {node.module}"
                )
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            raise AssertionError("publish/local_sync.py must never call print()")

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "render_bundle",
        session_core_editions,
        nested_dist=True,
    )
    state_path = tmp_path / "state.json"
    write_published_ledger(PublishedLedger(), state_path)
    summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    raw = serialize_local_sync_summary_bytes(summary)
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")
    parsed = json.loads(raw.decode("utf-8"))
    assert parsed["ok"] is True
    assert parsed["dry_run"] is True

    text = render_local_sync_summary_text(summary)
    assert "\r" not in text
    assert text.endswith("\n")
    assert "dry_run_prepared" in text
    assert "summer" in text
    assert "winter" in text


def test_publish_barrel_exports_phase14_symbols_in_ruf022_order() -> None:
    """Verify ets2_realism.publish exports all Phase 14 symbols in strict RUF022 3-group order."""
    import ets2_realism.publish as publish_pkg

    expected_phase14 = {
        "DEFAULT_ALERT_ISSUE_MAX_CHARS",
        "DEFAULT_PHASE_A_ARTIFACT_NAME",
        "DEFAULT_PHASE_A_BRANCH",
        "DEFAULT_PHASE_A_WORKFLOW",
        "LOCAL_SYNC_ALLOWLISTED_GIT_FILES",
        "LocalSyncEditionOutcome",
        "LocalSyncEditionStatus",
        "LocalSyncSummary",
        "LocalSyncTarget",
        "render_local_sync_summary_text",
        "render_publish_alert_issue_markdown",
        "run_local_workshop_sync",
        "serialize_local_sync_summary_bytes",
    }
    assert expected_phase14 <= set(publish_pkg.__all__)
    assert len(publish_pkg.__all__) == len(set(publish_pkg.__all__))
    assert publish_pkg.__all__ == sorted(
        publish_pkg.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
    for name in expected_phase14:
        assert hasattr(publish_pkg, name), f"Missing barrel attribute {name!r}"


def test_cli_publish_gate_allow_core_anomalies_vs_validator_blocker(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify CLI publish gate --allow-core-anomalies overrides Core anomalies but never SCS."""
    from ets2_realism.cli import main

    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(
        json.dumps(_clean_fetch_summary_payload(ok=False, eu_tier1=0)),
        encoding="utf-8",
    )
    clean_val = tmp_path / "val_clean.json"
    clean_val.write_text(
        json.dumps(
            {
                "target": "summer",
                "mode": "workshop",
                "ok": True,
                "error_count": 0,
                "warning_count": 0,
                "issues": [],
            }
        ),
        encoding="utf-8",
    )
    bad_val = tmp_path / "val_bad.json"
    bad_val.write_text(
        json.dumps(
            {
                "target": "summer",
                "mode": "workshop",
                "ok": False,
                "error_count": 1,
                "warning_count": 0,
                "issues": [
                    {
                        "code": "ETS2R-INV-LICENSE-TAINT",
                        "severity": "error",
                        "path": "universal/manifest.sii",
                        "detail": "License taint detected",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    rc_allow = main(
        [
            "publish",
            "gate",
            "--fetch-summary",
            str(fetch_path),
            "--validation-report",
            str(clean_val),
            "--allow-core-anomalies",
            "--json",
        ]
    )
    cap_allow = capsys.readouterr()
    assert rc_allow == 0
    assert cap_allow.err == ""
    data_allow = json.loads(cap_allow.out)
    assert data_allow["allow"] is True
    assert data_allow["allow_core_anomalies"] is True
    assert len(data_allow["overridden_anomaly_reasons"]) >= 1

    rc_block = main(
        [
            "publish",
            "gate",
            "--fetch-summary",
            str(fetch_path),
            "--validation-report",
            str(bad_val),
            "--allow-core-anomalies",
            "--json",
        ]
    )
    cap_block = capsys.readouterr()
    assert rc_block == 2
    data_block = json.loads(cap_block.out)
    assert data_block["allow"] is False
    assert any(r["code"] == "ETS2R-INV-LICENSE-TAINT" for r in data_block["blocking_reasons"])


def test_cli_publish_steamcmd_run_cached_login_and_release_summary_binding(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify steamcmd-run --auth-mode cached_login + --release-summary + zero secret flags."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish.steamcmd import load_publish_receipt

    steamcmd_dir = tmp_path / "steamcmd_bin"
    steamcmd_dir.mkdir(parents=True, exist_ok=True)
    steamcmd_exe = steamcmd_dir / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    vdf_path = tmp_path / "workshop-summer.vdf"
    vdf_path.write_text(
        '"workshopitem"\n{\n'
        '\t"appid"\t\t"227300"\n'
        '\t"publishedfileid"\t\t"3111111111"\n'
        f'\t"contentfolder"\t\t"{str(tmp_path / "stage").replace(chr(92), chr(92) * 2)}"\n'
        '\t"changenote"\t\t"Weekly update"\n'
        "}\n",
        encoding="utf-8",
    )

    summer_sha = "1" * 64
    winter_sha = "2" * 64
    release_summary = PhaseAReleaseSummary(
        build_date="2026-11-20",
        force_run=False,
        any_changed=True,
        snapshots_changed=False,
        summer_changed=True,
        winter_changed=False,
        changed_editions=["summer"],
        editions={
            "summer": EditionReleaseResult(
                edition="summer",
                changed=True,
                snapshot_changed=False,
                package_version="1.62-2026.47",
                previous_package_version=None,
                payload_sha256=summer_sha,
                snapshot_sha256="3" * 64,
                workshop_dir=Path("dist/workshop/summer"),
                local_zip_path=Path("dist/local/summer.zip"),
                snapshot_path=Path("dist/snapshots/summer.json"),
                changelog_path=Path("CHANGELOG_SUMMER.md"),
                validation_ok=True,
            ),
            "winter": EditionReleaseResult(
                edition="winter",
                changed=False,
                snapshot_changed=False,
                package_version="1.62-2026.46",
                previous_package_version="1.62-2026.46",
                payload_sha256=winter_sha,
                snapshot_sha256="4" * 64,
                workshop_dir=Path("dist/workshop/winter"),
                local_zip_path=Path("dist/local/winter.zip"),
                snapshot_path=Path("dist/snapshots/winter.json"),
                changelog_path=None,
                validation_ok=True,
            ),
        },
    )
    release_summary_path = tmp_path / "release_summary.json"
    release_summary_path.write_text(
        json.dumps(release_summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("STEAM_USERNAME", "cached_user")
    monkeypatch.delenv("STEAM_PASSWORD", raising=False)
    monkeypatch.delenv("STEAM_SHARED_SECRET", raising=False)
    monkeypatch.delenv("STEAM_CONFIG_VDF", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    seen_cwds: list[str | None] = []

    def fake_run(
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
        seen_cwds.append(str(cwd) if cwd is not None else None)
        cmd = list(args)
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        return subprocess.CompletedProcess(
            cmd,
            0,
            "Logged in OK\nWorkshop item 3111111111\nCommitting update...Success.\n",
            "",
        )

    monkeypatch.setattr(publish_cmd_mod.subprocess, "run", fake_run)

    receipt_out = tmp_path / "summer-receipt.json"
    rc = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(steamcmd_exe),
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3111111111",
            "--auth-mode",
            "cached_login",
            "--release-summary",
            str(release_summary_path),
            "--receipt-out",
            str(receipt_out),
            "--temp-root",
            str(tmp_path / "temp_sc"),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0, cap.err
    assert seen_cwds == [str(steamcmd_dir), str(steamcmd_dir)]
    receipt = load_publish_receipt(receipt_out)
    assert receipt.ok is True
    assert receipt.auth_mode == "cached_login"
    assert receipt.payload_sha256 == summer_sha
    assert receipt.package_version == "1.62-2026.47"

    # Zero secret CLI argv flags remain forbidden
    for forbidden_flag in ("--password", "--shared-secret", "--config-vdf"):
        rc_bad = main(
            [
                "publish",
                "steamcmd-run",
                "--steamcmd",
                str(steamcmd_exe),
                "--vdf",
                str(vdf_path),
                "--edition",
                "summer",
                "--publishedfileid",
                "3111111111",
                "--receipt-out",
                str(receipt_out),
                forbidden_flag,
                "secret-value",
            ]
        )
        assert rc_bad == 2
        capsys.readouterr()


def test_cli_publish_finalize_ledger_phase_a_handoff_and_conflict(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify finalize-ledger --phase-a-handoff promotes without receipts and rejects conflicts."""
    from ets2_realism.cli import main
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt, write_publish_receipt

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    cl_in = tmp_path / "cl_in"
    cl_out = tmp_path / "cl_out"
    cl_in.mkdir(parents=True, exist_ok=True)
    cl_out.mkdir(parents=True, exist_ok=True)
    (cl_in / "CHANGELOG_SUMMER.md").write_text("# Summer\n", encoding="utf-8")

    cand_summer = PublishedEditionState(
        anchor_date="2026-11-20",
        baseline_game_version="1.62.3.3s",
        country_count=36,
        file_count=579,
        package_version="1.62-2026.47",
        payload_sha256="a" * 64,
        snapshot_sha256="b" * 64,
    )
    summary = PhaseAReleaseSummary(
        build_date="2026-11-20",
        force_run=False,
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=False,
        changed_editions=["summer"],
        editions={
            "summer": EditionReleaseResult(
                edition="summer",
                changed=True,
                snapshot_changed=True,
                package_version="1.62-2026.47",
                previous_package_version=None,
                payload_sha256="a" * 64,
                snapshot_sha256="b" * 64,
                workshop_dir=Path("dist/workshop/summer"),
                local_zip_path=Path("dist/local/summer.zip"),
                snapshot_path=Path("dist/snapshots/summer.json"),
                changelog_path=Path("CHANGELOG_SUMMER.md"),
                validation_ok=True,
                candidate_state=cand_summer,
            ),
            "winter": EditionReleaseResult(
                edition="winter",
                changed=False,
                snapshot_changed=False,
                package_version="1.62-2026.46",
                previous_package_version=None,
                payload_sha256="c" * 64,
                snapshot_sha256="d" * 64,
                workshop_dir=Path("dist/workshop/winter"),
                local_zip_path=Path("dist/local/winter.zip"),
                snapshot_path=Path("dist/snapshots/winter.json"),
                changelog_path=None,
                validation_ok=True,
                candidate_state=None,
            ),
        },
    )
    rel_path = tmp_path / "release_summary.json"
    rel_path.write_text(
        json.dumps(summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    rc_ok = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(rel_path),
            "--phase-a-handoff",
            "--write-state",
            "--changelogs-in-dir",
            str(cl_in),
            "--changelogs-out-dir",
            str(cl_out),
            "--json",
        ]
    )
    cap_ok = capsys.readouterr()
    assert rc_ok == 0, cap_ok.err
    res_data = json.loads(cap_ok.out)
    assert res_data["advanced_editions"] == ["summer"]
    assert res_data["wrote_ledger"] is True
    assert (cl_out / "CHANGELOG_SUMMER.md").is_file()
    assert set(load_published_ledger(state_path).editions.keys()) == {"summer"}

    receipt_path = tmp_path / "summer-receipt.json"
    write_publish_receipt(
        SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3111111111,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            payload_sha256="a" * 64,
            package_version="1.62-2026.47",
        ),
        receipt_path,
    )
    rc_conflict = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(rel_path),
            "--phase-a-handoff",
            "--receipt",
            str(receipt_path),
        ]
    )
    cap_conflict = capsys.readouterr()
    assert rc_conflict == 1
    assert "cannot be combined" in cap_conflict.err


def test_cli_publish_format_summary_alert_issue_pr_body_and_receipt_compat(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify format-summary alert-issue, Phase B pr-body, receipt-summary, and github-output."""
    from ets2_realism.cli import main
    from ets2_realism.publish.gate import (
        AnomalyGateReport,
        GateFinding,
        serialize_gate_report_bytes,
    )
    from ets2_realism.publish.ledger import (
        LedgerFinalizationResult,
        serialize_finalization_result_bytes,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt, write_publish_receipt

    gate_path = tmp_path / "gate_report.json"
    gate_report = AnomalyGateReport(
        allow=False,
        exit_code=2,
        max_core_fallbacks=6,
        core_runtime_fallback_count=8,
        core_runtime_fallback_iso2s=["DE", "FR"],
        eu_tier1_feeds_succeeded=0,
        validation_reports_checked=2,
        blocking_reasons=[
            GateFinding(
                code="eu_core_tier1_total_outage",
                severity="blocking",
                scope="pipeline",
                detail="All EU Tier 1 feeds failed",
            )
        ],
    )
    gate_path.write_bytes(serialize_gate_report_bytes(gate_report))

    fin_path = tmp_path / "finalization.json"
    fin_result = LedgerFinalizationResult(
        ledger=PublishedLedger(),
        ledger_changed=False,
        wrote_ledger=False,
        advanced_editions=[],
        retained_editions=["summer", "winter"],
        failed_editions=["winter"],
    )
    fin_path.write_bytes(serialize_finalization_result_bytes(fin_result))

    r_summer = tmp_path / "summer-receipt.json"
    r_winter = tmp_path / "winter-receipt.json"
    write_publish_receipt(
        SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3111111111,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            diagnostics=["RAW_INTERNAL_STEAMCMD_LINE_DO_NOT_LEAK"],
        ),
        r_summer,
    )
    write_publish_receipt(
        SteamCmdPublishReceipt(
            edition="winter",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3222222222,
            ok=False,
            exit_code=5,
            bootstrap_exit_code=0,
            success_confirmed=False,
            publishedfileid_confirmed=False,
            vdf_publishedfileid_matched=True,
            auth_failure_reason="access_denied",
            error_summary="Access Denied",
        ),
        r_winter,
    )

    rc_alert = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "alert-issue",
            "--gate-report",
            str(gate_path),
            "--finalization-report",
            str(fin_path),
            "--receipt",
            str(r_summer),
            "--receipt",
            str(r_winter),
            "--cloud-phase-b",
            "--summer-job-result",
            "success",
            "--winter-job-result",
            "failure",
            "--run-url",
            "https://github.com/MissionWAR/ETS2-Country-Realism/actions/runs/123",
            "--max-chars",
            "4000",
        ]
    )
    cap_alert = capsys.readouterr()
    assert rc_alert == 0, cap_alert.err
    assert "## Workshop Publish Alert" in cap_alert.out
    assert "eu_core_tier1_total_outage" in cap_alert.out
    assert "access_denied" in cap_alert.out
    assert "RAW_INTERNAL_STEAMCMD_LINE_DO_NOT_LEAK" not in cap_alert.out
    assert len(cap_alert.out) <= 4000

    # Enhanced Phase B pr-body
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps(_clean_fetch_summary_payload()), encoding="utf-8")
    rc_pr = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "pr-body",
            "--fetch-summary",
            str(fetch_path),
            "--gate-report",
            str(gate_path),
            "--finalization-report",
            str(fin_path),
            "--receipt",
            str(r_summer),
            "--cloud-phase-b",
            "--run-url",
            "https://github.com/MissionWAR/ETS2-Country-Realism/actions/runs/123",
        ]
    )
    cap_pr = capsys.readouterr()
    assert rc_pr == 0, cap_pr.err
    assert "### Anomaly Gate Status" in cap_pr.out
    assert "### Workshop Upload Receipts" in cap_pr.out
    assert "### Ledger Finalization Status" in cap_pr.out

    # receipt-summary rejects > 1 --receipt
    rc_multi = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "receipt-summary",
            "--receipt",
            str(r_summer),
            "--receipt",
            str(r_winter),
        ]
    )
    cap_multi = capsys.readouterr()
    assert rc_multi == 1
    assert "receipt-summary" in cap_multi.err


def test_cli_publish_local_sync_wiring_env_fallbacks_and_exit_codes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify CLI publish local-sync parses all flags, resolves env fallbacks, and maps exit."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish.gate import AnomalyGateReport
    from ets2_realism.publish.local_sync import LocalSyncEditionOutcome, LocalSyncSummary

    captured_kwargs: dict[str, object] = {}

    def fake_run_local_sync(**kwargs: object) -> LocalSyncSummary:
        captured_kwargs.clear()
        captured_kwargs.update(kwargs)
        exit_code_val = 2 if kwargs.get("force") else 0
        return LocalSyncSummary(
            bundle_dir=tmp_path / "bundle",
            downloaded_run_id=None,
            target_edition="all",
            layout="dir",
            dry_run=bool(kwargs.get("dry_run")),
            force=bool(kwargs.get("force")),
            allow_core_anomalies=bool(kwargs.get("allow_core_anomalies")),
            gate_report=AnomalyGateReport(
                allow=exit_code_val == 0,
                exit_code=0 if exit_code_val == 0 else 2,
                max_core_fallbacks=6,
                core_runtime_fallback_count=0,
                eu_tier1_feeds_succeeded=8,
                validation_reports_checked=2,
            ),
            editions={
                "summer": LocalSyncEditionOutcome(edition="summer", status="dry_run_prepared"),
                "winter": LocalSyncEditionOutcome(edition="winter", status="dry_run_prepared"),
            },
            ok=exit_code_val == 0,
            exit_code=exit_code_val,
        )

    monkeypatch.setattr(publish_cmd_mod, "run_local_workshop_sync", fake_run_local_sync)
    monkeypatch.setenv("STEAM_USERNAME", "env_user")
    monkeypatch.setenv("STEAM_SUMMER_ITEM_ID", "3111111111")
    monkeypatch.setenv("STEAM_WINTER_ITEM_ID", "3222222222")

    out_json = tmp_path / "local_sync.json"
    rc = main(
        [
            "publish",
            "local-sync",
            "--bundle-dir",
            str(tmp_path / "bundle"),
            "--dry-run",
            "--allow-core-anomalies",
            "--json",
            "--out",
            str(out_json),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0, cap.err
    assert captured_kwargs["steam_username"] == "env_user"
    assert captured_kwargs["summer_item_id"] == 3111111111
    assert captured_kwargs["winter_item_id"] == 3222222222
    assert captured_kwargs["dry_run"] is True
    assert captured_kwargs["allow_core_anomalies"] is True
    assert captured_kwargs["runner"] is publish_cmd_mod.subprocess.run
    assert json.loads(out_json.read_text("utf-8"))["ok"] is True

    # Exit code 2 propagation
    rc2 = main(["publish", "local-sync", "--force", "--dry-run"])
    cap2 = capsys.readouterr()
    assert rc2 == 2
    assert "Local Workshop sync: BLOCKED" in cap2.out


def test_windows_local_sync_launchers_hygiene_zero_taint_security_and_gitignore() -> None:
    """Verify scripts/local_workshop_sync.{ps1,cmd} and .gitignore hygiene and security (D-08)."""
    import re

    from ets2_realism.validate.invariants import check_license_taint_bytes
    from ets2_realism.validate.models import ValidationCollector

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    cmd_path = REPO_ROOT / "scripts" / "local_workshop_sync.cmd"
    gitignore_path = REPO_ROOT / ".gitignore"

    assert ps1_path.is_file(), "scripts/local_workshop_sync.ps1 must exist"
    assert cmd_path.is_file(), "scripts/local_workshop_sync.cmd must exist"
    assert gitignore_path.is_file(), ".gitignore must exist"

    for script_path in (ps1_path, cmd_path):
        raw = script_path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{script_path.name} must not have UTF-8 BOM"
        assert b"\r" not in raw, f"{script_path.name} must use LF line endings only"
        assert raw.endswith(b"\n"), f"{script_path.name} must end with trailing LF"

        collector = ValidationCollector()
        check_license_taint_bytes(raw, rel_path=script_path.name, collector=collector)
        assert collector.items == [], (
            f"License taint detected in {script_path.name}: {collector.items}"
        )

        text = raw.decode("utf-8")
        assert re.search(r"(?<![A-Za-z0-9])D:\\", text, re.IGNORECASE) is None, (
            f"{script_path.name} must not contain hardcoded D:\\ workstation paths"
        )
        assert re.search(r"\bETS2Data\b", text, re.IGNORECASE) is None, (
            f"{script_path.name} must not contain hardcoded ETS2Data workstation paths"
        )

    ps1_text = ps1_path.read_text("utf-8")
    assert "ConvertFrom-Json" in ps1_text
    assert "local_workshop_sync.local.json" in ps1_text
    assert "Invoke-Expression" not in ps1_text
    assert re.search(r"(?im)^\s*iex\b", ps1_text) is None
    assert re.search(r"(?im)^\s*\.\s+(?:\$ConfigPath|.*local_workshop_sync)", ps1_text) is None

    for param_name in (
        "$ConfigPath",
        "$BundleDir",
        "$SteamCmd",
        "$SteamUsername",
        "$SummerItemId",
        "$WinterItemId",
        "$TargetEdition",
        "$Layout",
        "$AllowCoreAnomalies",
        "$Force",
        "$DryRun",
        "$GitCommit",
        "$GitPush",
        "$NoPause",
    ):
        assert param_name in ps1_text, f"Missing parameter {param_name} in local_workshop_sync.ps1"

    for secret_key in ("steam_password", "shared_secret", "config_vdf"):
        assert secret_key in ps1_text, (
            f"local_workshop_sync.ps1 must explicitly reject secret key {secret_key!r} in JSON"
        )

    assert "ets2-realism" in ps1_text
    assert "local-sync" in ps1_text
    assert "UserInteractive" in ps1_text
    assert "LASTEXITCODE" in ps1_text

    cmd_text = cmd_path.read_text("utf-8")
    assert "where pwsh.exe" in cmd_text
    assert "pwsh.exe" in cmd_text
    assert "powershell.exe" in cmd_text
    assert '-NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*' in cmd_text
    assert "ERRORLEVEL" in cmd_text

    gitignore_lines = [line.strip() for line in gitignore_path.read_text("utf-8").splitlines()]
    assert "scripts/local_workshop_sync.local.json" in gitignore_lines


def _run_pwsh_redirected(
    pwsh_bin: str,
    pwsh_args: Sequence[str],
    *,
    tmp_dir: Path,
    label: str,
    timeout: float = 30.0,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run PowerShell non-interactively with temp-file stdio (avoids Windows pipe-EOF timeouts)."""
    cmd = [pwsh_bin, "-NoProfile", "-NonInteractive", *pwsh_args]
    stdout_path = tmp_dir / f"{label}.stdout.txt"
    stderr_path = tmp_dir / f"{label}.stderr.txt"
    with (
        stdout_path.open("wb") as out_fh,
        stderr_path.open("wb") as err_fh,
    ):
        if env is None:
            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                timeout=timeout,
                check=False,
            )
        else:
            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                timeout=timeout,
                env=dict(env),
                check=False,
            )
    stdout_text = stdout_path.read_bytes().decode("utf-8", errors="replace")
    stderr_text = stderr_path.read_bytes().decode("utf-8", errors="replace")
    return subprocess.CompletedProcess(
        args=cmd,
        returncode=proc.returncode,
        stdout=stdout_text,
        stderr=stderr_text,
    )


def test_windows_local_sync_ps1_ast_parses_cleanly(tmp_path: Path) -> None:
    """Parse scripts/local_workshop_sync.ps1 with PowerShell's AST parser (zero errors)."""
    import shutil

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    assert ps1_path.is_file(), "scripts/local_workshop_sync.ps1 must exist"
    pwsh_bin = shutil.which("pwsh") or shutil.which("powershell")
    if pwsh_bin is None:
        pytest.skip("pwsh/powershell not installed on host")

    parse_cmd = (
        "$errors = $null; "
        "$null = [System.Management.Automation.Language.Parser]::ParseFile("
        f"(Resolve-Path '{ps1_path.as_posix()}').Path, [ref]$null, [ref]$errors); "
        "if ($errors.Count -gt 0) { "
        "$errors | ForEach-Object { Write-Error $_.Message }; exit 1 "
        "}; Write-Output 'PS1_AST_OK'"
    )
    proc = _run_pwsh_redirected(
        pwsh_bin,
        ["-Command", parse_cmd],
        tmp_dir=tmp_path,
        label="ast_parse",
    )
    assert proc.returncode == 0, f"PowerShell AST parse failed: {proc.stderr}"
    assert "PS1_AST_OK" in proc.stdout


def test_windows_local_sync_ps1_rejects_missing_config_non_object_json_and_typos(
    tmp_path: Path,
) -> None:
    """WR-02: reject missing explicit -ConfigPath, non-object JSON, and invalid target/layout."""
    import shutil

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    ps1_text = ps1_path.read_text("utf-8")
    assert "$ErrorActionPreference = 'Continue'" in ps1_text
    assert "$configObject -isnot [PSCustomObject]" in ps1_text
    assert "$PSBoundParameters.ContainsKey('ConfigPath')" in ps1_text

    pwsh_bin = shutil.which("pwsh") or shutil.which("powershell")
    if pwsh_bin is None:
        pytest.skip("pwsh/powershell not installed on host")

    def _run_ps1(cfg_path: Path, label: str) -> subprocess.CompletedProcess[str]:
        return _run_pwsh_redirected(
            pwsh_bin,
            [
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ps1_path),
                "-ConfigPath",
                str(cfg_path),
                "-NoPause",
            ],
            tmp_dir=tmp_path,
            label=label,
        )

    # 1. Explicit -ConfigPath pointing to non-existent file fails explicitly
    missing_proc = _run_ps1(tmp_path / "does_not_exist.json", "missing_config")
    assert missing_proc.returncode == 1
    assert "Explicit -ConfigPath does not exist" in (missing_proc.stdout + missing_proc.stderr)

    # 2. Non-object JSON ([], null) fails explicitly
    for idx, bad_json in enumerate(("[]", "null")):
        bad_file = tmp_path / f"non_object_{idx}.json"
        bad_file.write_text(bad_json + "\n", encoding="utf-8", newline="\n")
        proc = _run_ps1(bad_file, f"non_object_{idx}")
        assert proc.returncode == 1
        assert "top-level JSON object" in (proc.stdout + proc.stderr)

    # 3. Invalid target_edition and layout typos fail explicitly (never silently fall back)
    bad_target = tmp_path / "bad_target.json"
    bad_target.write_text('{"target_edition": "sumer"}\n', encoding="utf-8", newline="\n")
    proc_target = _run_ps1(bad_target, "bad_target_edition")
    assert proc_target.returncode == 1
    assert "Invalid 'target_edition'" in (proc_target.stdout + proc_target.stderr)

    bad_layout = tmp_path / "bad_layout.json"
    bad_layout.write_text('{"layout": "zpi"}\n', encoding="utf-8", newline="\n")
    proc_layout = _run_ps1(bad_layout, "bad_layout")
    assert proc_layout.returncode == 1
    assert "Invalid 'layout'" in (proc_layout.stdout + proc_layout.stderr)


def _write_stub_uv_cmd(bin_dir: Path) -> Path:
    """Create a fast cross-platform stub uv shim recording argv lines to ETS2R_STUB_UV_OUT."""
    import os

    bin_dir.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        uv_cmd = bin_dir / "uv.cmd"
        uv_cmd.write_text(
            "@echo off\r\n"
            'if "%ETS2R_STUB_UV_OUT%"=="" exit /b 99\r\n'
            '> "%ETS2R_STUB_UV_OUT%" type nul\r\n'
            ":loop\r\n"
            'if "%~1"=="" goto done\r\n'
            '>> "%ETS2R_STUB_UV_OUT%" echo %~1\r\n'
            "shift\r\n"
            "goto loop\r\n"
            ":done\r\n"
            "exit /b 0\r\n",
            encoding="ascii",
        )
        return uv_cmd

    uv_sh = bin_dir / "uv"
    uv_sh.write_text(
        "#!/bin/sh\n"
        'if [ -z "${ETS2R_STUB_UV_OUT:-}" ]; then exit 99; fi\n'
        ': > "$ETS2R_STUB_UV_OUT"\n'
        'for arg in "$@"; do\n'
        '  printf "%s\\n" "$arg" >> "$ETS2R_STUB_UV_OUT"\n'
        "done\n"
        "exit 0\n",
        encoding="ascii",
        newline="\n",
    )
    uv_sh.chmod(0o755)
    return uv_sh


def test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards(
    tmp_path: Path,
) -> None:
    """Phase 17 (D-14, D-15): PS 5.1 syntax, CLI>env>JSON precedence, and conflict guards."""
    import os
    import re
    import shutil

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    raw = ps1_path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")

    ps1_text = raw.decode("utf-8")
    # Strict PowerShell 5.1 compatibility: zero PS 7+ ?:, ??, or -AsHashtable
    assert "??" not in ps1_text
    assert "-AsHashtable" not in ps1_text
    assert re.search(r"(?<!\()\?\s+[^:\n]+\s+:", ps1_text) is None
    assert "Resolve-JsonBoolSetting" in ps1_text
    for param_name in (
        "$SyncScope",
        "$IncludeProMods",
        "$ProModsOnly",
        "$ProModsSummerItemId",
        "$ProModsWinterItemId",
        "$ModDir",
        "$SnapshotsDir",
        "$ProModsState",
        "$AllowPartialPacks",
        "$StrictSmokeProbe",
        "$NoSmokeProbe",
    ):
        assert param_name in ps1_text, f"Missing parameter {param_name}"

    pwsh_bin = shutil.which("pwsh") or shutil.which("powershell")
    if pwsh_bin is None:
        pytest.skip("pwsh/powershell not installed on host")

    stub_bin = tmp_path / "stub_bin"
    _write_stub_uv_cmd(stub_bin)

    base_env = dict(os.environ)
    for var in (
        "ETS2R_STEAMCMD",
        "STEAM_USERNAME",
        "STEAM_SUMMER_ITEM_ID",
        "STEAM_WINTER_ITEM_ID",
        "STEAM_PROMODS_SUMMER_ITEM_ID",
        "STEAM_PROMODS_WINTER_ITEM_ID",
        "ETS2_MOD_DIR",
    ):
        base_env.pop(var, None)
    base_env["PATH"] = f"{stub_bin}{os.pathsep}{base_env.get('PATH', '')}"

    # 1. Direct -File invocation: Core-only default never leaks ambient env or JSON ProMods settings
    core_cfg = tmp_path / "core_ambient.json"
    core_cfg.write_text(
        json.dumps(
            {
                "steamcmd": r"C:\steamcmd\steamcmd.exe",
                "steam_username": "local_user",
                "summer_item_id": "3111111111",
                "winter_item_id": "3222222222",
                "promods_summer_item_id": "3846827813",
                "promods_winter_item_id": "3846828948",
                "mod_dir": r"C:\json\mod",
                "snapshots_dir": r"C:\json\snaps",
                "promods_state": "state/custom_pm.local.json",
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    core_uv_out = tmp_path / "uv_core.txt"
    core_env = dict(base_env)
    core_env["ETS2R_STUB_UV_OUT"] = str(core_uv_out)
    core_env["STEAM_PROMODS_SUMMER_ITEM_ID"] = "3846827813"
    core_env["STEAM_PROMODS_WINTER_ITEM_ID"] = "3846828948"
    core_env["ETS2_MOD_DIR"] = r"C:\env\mod"

    proc_core = _run_pwsh_redirected(
        pwsh_bin,
        [
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps1_path),
            "-ConfigPath",
            str(core_cfg),
            "-NoPause",
        ],
        tmp_dir=tmp_path,
        label="core_default_no_leak",
        timeout=45.0,
        env=core_env,
    )
    assert proc_core.returncode == 0, proc_core.stdout + proc_core.stderr
    core_args = [line.strip() for line in core_uv_out.read_text("utf-8").splitlines() if line]
    assert core_args[:5] == ["run", "--offline", "ets2-realism", "publish", "local-sync"]
    assert "--summer-item-id" in core_args
    assert "3111111111" in core_args
    assert "--winter-item-id" in core_args
    assert "3222222222" in core_args
    for forbidden_flag in (
        "--sync-scope",
        "--promods-summer-item-id",
        "--promods-winter-item-id",
        "--mod-dir",
        "--snapshots-dir",
        "--promods-state",
        "--allow-partial-packs",
        "--no-smoke-probe",
        "--strict-smoke-probe",
    ):
        assert forbidden_flag not in core_args, (
            f"Core-only default must not emit {forbidden_flag}: {core_args}"
        )

    # 2. Direct -File invocation: JSON 4-edition + env precedence (env > JSON) + JSON bools
    all_cfg = tmp_path / "all_json_env.json"
    all_cfg.write_text(
        json.dumps(
            {
                "steamcmd": r"C:\steamcmd\steamcmd.exe",
                "steam_username": "local_user",
                "summer_item_id": "3111111111",
                "winter_item_id": "3222222222",
                "sync_scope": "all",
                "promods_summer_item_id": "3800000001",
                "promods_winter_item_id": "3800000002",
                "mod_dir": r"C:\json\mod",
                "snapshots_dir": r"C:\json\snaps",
                "promods_state": "state/json_pm.local.json",
                "allow_partial_packs": True,
                "smoke_probe": False,
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    all_uv_out = tmp_path / "uv_all_env.txt"
    all_env = dict(base_env)
    all_env["ETS2R_STUB_UV_OUT"] = str(all_uv_out)
    all_env["STEAM_PROMODS_SUMMER_ITEM_ID"] = "3846827813"
    all_env["ETS2_MOD_DIR"] = r"C:\env\mod"

    proc_all = _run_pwsh_redirected(
        pwsh_bin,
        [
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps1_path),
            "-ConfigPath",
            str(all_cfg),
            "-NoPause",
        ],
        tmp_dir=tmp_path,
        label="json_env_precedence",
        timeout=45.0,
        env=all_env,
    )
    assert proc_all.returncode == 0, proc_all.stdout + proc_all.stderr
    all_args = [line.strip() for line in all_uv_out.read_text("utf-8").splitlines() if line]
    assert all_args[all_args.index("--sync-scope") + 1] == "all"
    assert all_args[all_args.index("--promods-summer-item-id") + 1] == "3846827813"
    assert all_args[all_args.index("--promods-winter-item-id") + 1] == "3800000002"
    assert all_args[all_args.index("--mod-dir") + 1] == r"C:\env\mod"
    assert all_args[all_args.index("--snapshots-dir") + 1] == r"C:\json\snaps"
    assert all_args[all_args.index("--promods-state") + 1] == "state/json_pm.local.json"
    assert "--allow-partial-packs" in all_args
    assert "--no-smoke-probe" in all_args
    assert "--strict-smoke-probe" not in all_args

    # 3. Batched in-process harness exercising CLI > env > JSON overrides & contradictory combos
    strict_cfg = tmp_path / "strict_json.json"
    strict_cfg.write_text(
        json.dumps(
            {
                "summer_item_id": "3111111111",
                "winter_item_id": "3222222222",
                "include_promods": False,
                "strict_smoke_probe": True,
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    bad_scope_cfg = tmp_path / "bad_scope.json"
    bad_scope_cfg.write_text(
        json.dumps({"sync_scope": "core", "include_promods": True}) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    bad_smoke_cfg = tmp_path / "bad_smoke.json"
    bad_smoke_cfg.write_text(
        json.dumps({"smoke_probe": False, "strict_smoke_probe": True}) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    harness_out = tmp_path / "precedence_harness.json"
    harness_ps1 = tmp_path / "precedence_harness.ps1"
    harness_ps1.write_text(
        "$ErrorActionPreference = 'Stop'\n"
        f"$ps1 = '{ps1_path.as_posix()}'\n"
        f"$tmp = '{tmp_path.as_posix()}'\n"
        "$results = @()\n"
        "function Invoke-Case([string]$Name, [hashtable]$Params, [hashtable]$EnvMap) {\n"
        "  $uvFile = Join-Path $tmp ('uv_' + $Name + '.txt')\n"
        "  if (Test-Path -LiteralPath $uvFile) { Remove-Item -LiteralPath $uvFile -Force }\n"
        "  $env:ETS2R_STUB_UV_OUT = $uvFile\n"
        "  $pmVars = @(\n"
        "    'STEAM_PROMODS_SUMMER_ITEM_ID',\n"
        "    'STEAM_PROMODS_WINTER_ITEM_ID',\n"
        "    'ETS2_MOD_DIR'\n"
        "  )\n"
        "  foreach ($k in $pmVars) {\n"
        "    [Environment]::SetEnvironmentVariable($k, $null, 'Process')\n"
        "  }\n"
        "  foreach ($k in $EnvMap.Keys) {\n"
        "    [Environment]::SetEnvironmentVariable($k, $EnvMap[$k], 'Process')\n"
        "  }\n"
        "  $out = (& $ps1 @Params -NoPause 6>&1 | Out-String)\n"
        "  $rc = [int]$LASTEXITCODE\n"
        "  $uvCalled = Test-Path -LiteralPath $uvFile\n"
        "  $uvLines = if ($uvCalled) { @(Get-Content -LiteralPath $uvFile) } else { @() }\n"
        "  return [PSCustomObject]@{\n"
        "    name = $Name; rc = $rc; uv_called = $uvCalled;\n"
        "    uv_args = $uvLines; output = $out\n"
        "  }\n"
        "}\n"
        f"$allCfg = '{all_cfg.as_posix()}'\n"
        f"$strictCfg = '{strict_cfg.as_posix()}'\n"
        f"$badScopeCfg = '{bad_scope_cfg.as_posix()}'\n"
        f"$badSmokeCfg = '{bad_smoke_cfg.as_posix()}'\n"
        "$results += Invoke-Case 'cli_overrides' @{\n"
        "  ConfigPath = $allCfg; ProModsOnly = $true;\n"
        "  ProModsSummerItemId = '3999000001'; ProModsWinterItemId = '3999000002';\n"
        "  ModDir = 'C:\\cli\\mod'; SnapshotsDir = 'C:\\cli\\snaps';\n"
        "  ProModsState = 'state/cli_pm.local.json'; StrictSmokeProbe = $true\n"
        "} @{ STEAM_PROMODS_SUMMER_ITEM_ID = '3846827813'; ETS2_MOD_DIR = 'C:\\env\\mod' }\n"
        "$results += Invoke-Case 'include_and_nosmoke' @{\n"
        "  ConfigPath = $strictCfg; IncludeProMods = $true;\n"
        "  AllowPartialPacks = $true; NoSmokeProbe = $true\n"
        "} @{}\n"
        "$results += Invoke-Case 'conflict_inc_only' @{\n"
        "  ConfigPath = $strictCfg; IncludeProMods = $true; ProModsOnly = $true\n"
        "} @{}\n"
        "$results += Invoke-Case 'conflict_core_inc' @{\n"
        "  ConfigPath = $strictCfg; SyncScope = 'core'; IncludeProMods = $true\n"
        "} @{}\n"
        "$results += Invoke-Case 'conflict_smoke_cli' @{\n"
        "  ConfigPath = $strictCfg; NoSmokeProbe = $true; StrictSmokeProbe = $true\n"
        "} @{}\n"
        "$results += Invoke-Case 'conflict_scope_json' @{ ConfigPath = $badScopeCfg } @{}\n"
        "$results += Invoke-Case 'conflict_smoke_json' @{ ConfigPath = $badSmokeCfg } @{}\n"
        "$jsonOut = $results | ConvertTo-Json -Depth 5\n"
        f"Set-Content -LiteralPath '{harness_out.as_posix()}' -Value $jsonOut -Encoding UTF8\n",
        encoding="utf-8",
        newline="\n",
    )
    proc_harness = _run_pwsh_redirected(
        pwsh_bin,
        ["-ExecutionPolicy", "Bypass", "-File", str(harness_ps1)],
        tmp_dir=tmp_path,
        label="precedence_harness",
        timeout=45.0,
        env=base_env,
    )
    assert proc_harness.returncode == 0, proc_harness.stdout + proc_harness.stderr
    cases = {entry["name"]: entry for entry in json.loads(harness_out.read_text("utf-8-sig"))}

    cli_case = cases["cli_overrides"]
    assert cli_case["rc"] == 0, cli_case["output"]
    assert cli_case["uv_called"] is True
    cli_args = [str(item) for item in cli_case["uv_args"]]
    assert cli_args[cli_args.index("--sync-scope") + 1] == "promods"
    assert cli_args[cli_args.index("--promods-summer-item-id") + 1] == "3999000001"
    assert cli_args[cli_args.index("--promods-winter-item-id") + 1] == "3999000002"
    assert cli_args[cli_args.index("--mod-dir") + 1] == r"C:\cli\mod"
    assert cli_args[cli_args.index("--snapshots-dir") + 1] == r"C:\cli\snaps"
    assert cli_args[cli_args.index("--promods-state") + 1] == "state/cli_pm.local.json"
    assert "--strict-smoke-probe" in cli_args
    assert "--no-smoke-probe" not in cli_args

    inc_case = cases["include_and_nosmoke"]
    assert inc_case["rc"] == 0, inc_case["output"]
    inc_args = [str(item) for item in inc_case["uv_args"]]
    assert inc_args[inc_args.index("--sync-scope") + 1] == "all"
    assert "--allow-partial-packs" in inc_args
    assert "--no-smoke-probe" in inc_args
    assert "--strict-smoke-probe" not in inc_args

    for conflict_name in (
        "conflict_inc_only",
        "conflict_core_inc",
        "conflict_smoke_cli",
        "conflict_scope_json",
        "conflict_smoke_json",
    ):
        item = cases[conflict_name]
        assert item["rc"] == 1, f"{conflict_name} expected rc=1, got {item}"
        assert item["uv_called"] is False, f"{conflict_name} must not invoke uv"


def test_windows_local_sync_ps1_rejects_new_forbidden_keys_bad_bools_and_duplicate_4_ids(
    tmp_path: Path,
) -> None:
    """Phase 17 (D-15): reject 8 forbidden keys, non-bool JSON flags, and duplicate/bad 4-IDs."""
    import os
    import shutil

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    pwsh_bin = shutil.which("pwsh") or shutil.which("powershell")
    if pwsh_bin is None:
        pytest.skip("pwsh/powershell not installed on host")

    stub_bin = tmp_path / "stub_bin"
    _write_stub_uv_cmd(stub_bin)

    base_env = dict(os.environ)
    for var in (
        "ETS2R_STEAMCMD",
        "STEAM_USERNAME",
        "STEAM_SUMMER_ITEM_ID",
        "STEAM_WINTER_ITEM_ID",
        "STEAM_PROMODS_SUMMER_ITEM_ID",
        "STEAM_PROMODS_WINTER_ITEM_ID",
        "ETS2_MOD_DIR",
    ):
        base_env.pop(var, None)
    base_env["PATH"] = f"{stub_bin}{os.pathsep}{base_env.get('PATH', '')}"

    # 1. Direct -File invocation verifying steam_web_api_key exits 1 before invoking uv
    api_key_cfg = tmp_path / "forbidden_api_key.json"
    api_key_cfg.write_text('{"steam_web_api_key": "fake-secret"}\n', encoding="utf-8", newline="\n")
    direct_uv_out = tmp_path / "uv_direct_api_key.txt"
    direct_env = dict(base_env)
    direct_env["ETS2R_STUB_UV_OUT"] = str(direct_uv_out)
    proc_api = _run_pwsh_redirected(
        pwsh_bin,
        [
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps1_path),
            "-ConfigPath",
            str(api_key_cfg),
            "-NoPause",
        ],
        tmp_dir=tmp_path,
        label="forbidden_steam_web_api_key",
        timeout=45.0,
        env=direct_env,
    )
    assert proc_api.returncode == 1
    assert "forbidden secret key" in (proc_api.stdout + proc_api.stderr)
    assert not direct_uv_out.exists(), "uv must never be invoked on forbidden secret key"

    # 2. Batched harness testing all 8 forbidden keys, bad JSON bools, and duplicate/invalid 4-IDs
    cfg_specs: dict[str, dict[str, object]] = {
        "forbid_web_api_key": {"WEB_API_KEY": "fake"},
        "forbid_steam_password": {"Steam_Password": "x"},
        "forbid_password": {"password": "x"},
        "forbid_shared_secret": {"shared_secret": "x"},
        "forbid_steam_shared_secret": {"steam_shared_secret": "x"},
        "forbid_config_vdf": {"config_vdf": "x"},
        "forbid_steam_config_vdf": {"steam_config_vdf": "x"},
        "bool_include_str": {"include_promods": "false"},
        "bool_smoke_int": {"smoke_probe": 0},
        "bool_partial_str": {"allow_partial_packs": "true"},
        "bool_strict_int": {"strict_smoke_probe": 1},
        "dup_core_vs_pm": {
            "sync_scope": "all",
            "summer_item_id": "3111111111",
            "winter_item_id": "3222222222",
            "promods_summer_item_id": "3111111111",
            "promods_winter_item_id": "3846828948",
        },
        "dup_pm_pair": {
            "sync_scope": "promods",
            "promods_summer_item_id": "3846827813",
            "promods_winter_item_id": "3846827813",
        },
        "dup_core_pair": {
            "summer_item_id": "3111111111",
            "winter_item_id": "3111111111",
        },
        "bad_id_zero": {
            "sync_scope": "all",
            "promods_summer_item_id": "0",
        },
        "bad_id_alpha": {
            "sync_scope": "promods",
            "promods_winter_item_id": "abc",
        },
        "core_ambient_ok": {
            "summer_item_id": "3111111111",
            "winter_item_id": "3222222222",
        },
    }
    for name, payload in cfg_specs.items():
        (tmp_path / f"{name}.json").write_text(
            json.dumps(payload) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    harness_out = tmp_path / "guards_harness.json"
    harness_ps1 = tmp_path / "guards_harness.ps1"
    lines = [
        "$ErrorActionPreference = 'Stop'",
        f"$ps1 = '{ps1_path.as_posix()}'",
        f"$tmp = '{tmp_path.as_posix()}'",
        "$results = @()",
        "function Invoke-Guard([string]$Name, [hashtable]$Params, [hashtable]$EnvMap) {",
        "  $uvFile = Join-Path $tmp ('uv_' + $Name + '.txt')",
        "  if (Test-Path -LiteralPath $uvFile) { Remove-Item -LiteralPath $uvFile -Force }",
        "  $env:ETS2R_STUB_UV_OUT = $uvFile",
        "  foreach ($k in @('STEAM_PROMODS_SUMMER_ITEM_ID','STEAM_PROMODS_WINTER_ITEM_ID')) {",
        "    [Environment]::SetEnvironmentVariable($k, $null, 'Process')",
        "  }",
        "  foreach ($k in $EnvMap.Keys) {",
        "    [Environment]::SetEnvironmentVariable($k, $EnvMap[$k], 'Process')",
        "  }",
        "  $out = (& $ps1 @Params -NoPause 6>&1 | Out-String)",
        "  $rc = [int]$LASTEXITCODE",
        "  $uvCalled = Test-Path -LiteralPath $uvFile",
        "  return [PSCustomObject]@{",
        "    name = $Name; rc = $rc; uv_called = $uvCalled; output = $out",
        "  }",
        "}",
    ]
    for name in cfg_specs:
        cfg_posix = (tmp_path / f"{name}.json").as_posix()
        if name == "core_ambient_ok":
            # Ambient colliding ProMods env var MUST NOT fail Core-only runs (D-02)
            lines.append(
                f"$results += Invoke-Guard '{name}' @{{ ConfigPath = '{cfg_posix}' }} "
                "@{ STEAM_PROMODS_SUMMER_ITEM_ID = '3111111111' }"
            )
            # Explicit CLI -ProModsSummerItemId colliding with Core summer_item_id MUST fail
            lines.append(
                f"$results += Invoke-Guard 'dup_cli_pm_on_core' "
                f"@{{ ConfigPath = '{cfg_posix}'; ProModsSummerItemId = '3111111111' }} @{{}}"
            )
        else:
            lines.append(
                f"$results += Invoke-Guard '{name}' @{{ ConfigPath = '{cfg_posix}' }} @{{}}"
            )
    lines.append("$jsonOut = $results | ConvertTo-Json -Depth 4")
    lines.append(
        f"Set-Content -LiteralPath '{harness_out.as_posix()}' -Value $jsonOut -Encoding UTF8"
    )
    harness_ps1.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    proc_guard = _run_pwsh_redirected(
        pwsh_bin,
        ["-ExecutionPolicy", "Bypass", "-File", str(harness_ps1)],
        tmp_dir=tmp_path,
        label="guards_harness",
        timeout=45.0,
        env=base_env,
    )
    assert proc_guard.returncode == 0, proc_guard.stdout + proc_guard.stderr
    guard_cases = {entry["name"]: entry for entry in json.loads(harness_out.read_text("utf-8-sig"))}

    for name in cfg_specs:
        if name == "core_ambient_ok":
            assert guard_cases[name]["rc"] == 0, guard_cases[name]["output"]
            assert guard_cases[name]["uv_called"] is True
            continue
        entry = guard_cases[name]
        assert entry["rc"] == 1, f"{name} expected rc=1, got {entry}"
        assert entry["uv_called"] is False, f"{name} must not invoke uv"
        if name.startswith("forbid_"):
            assert "forbidden secret key" in entry["output"]
        elif name.startswith("bool_"):
            assert "boolean" in entry["output"].lower()
        elif name.startswith("dup_"):
            assert "duplicate" in entry["output"].lower()
        elif name.startswith("bad_id_"):
            assert "positive integer" in entry["output"].lower()

    assert guard_cases["dup_cli_pm_on_core"]["rc"] == 1
    assert guard_cases["dup_cli_pm_on_core"]["uv_called"] is False
    assert "duplicate" in guard_cases["dup_cli_pm_on_core"]["output"].lower()


def test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-11: both Windows pwsh tests use _run_pwsh_redirected with -NonInteractive & temp files."""
    from typing import Any, BinaryIO, cast

    tree = ast.parse(Path(__file__).read_text("utf-8"))
    target_names = {
        "test_windows_local_sync_ps1_ast_parses_cleanly",
        "test_windows_local_sync_ps1_rejects_missing_config_non_object_json_and_typos",
        "test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards",
        "test_windows_local_sync_ps1_rejects_new_forbidden_keys_bad_bools_and_duplicate_4_ids",
    }
    found_funcs: dict[str, ast.FunctionDef] = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in target_names
    }
    assert set(found_funcs) == target_names

    for fn_name, fn_node in found_funcs.items():
        called_names: set[str] = set()
        used_capture_output = False
        for child in ast.walk(fn_node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name):
                    called_names.add(child.func.id)
                for kw in child.keywords:
                    if kw.arg == "capture_output":
                        used_capture_output = True
        assert not used_capture_output, f"{fn_name} must not use capture_output=True pipes"
        assert "_run_pwsh_redirected" in called_names, (
            f"{fn_name} must invoke _run_pwsh_redirected()"
        )

    helper = globals().get("_run_pwsh_redirected")
    assert callable(helper), "_run_pwsh_redirected helper must be defined"

    captured_calls: list[dict[str, object]] = []

    def fake_subprocess_run(
        args: Sequence[str],
        **kwargs: Any,
    ) -> subprocess.CompletedProcess[bytes]:
        captured_calls.append({"args": list(args), "kwargs": dict(kwargs)})
        out_fh = cast(BinaryIO, kwargs["stdout"])
        err_fh = cast(BinaryIO, kwargs["stderr"])
        out_fh.write(b"PS1_AST_OK\xff\n")
        err_fh.write(b"err\xfe\n")
        out_fh.flush()
        err_fh.flush()
        return subprocess.CompletedProcess(list(args), 0)

    monkeypatch.setattr(subprocess, "run", fake_subprocess_run)
    proc = cast(
        subprocess.CompletedProcess[str],
        helper(
            "pwsh",
            ["-Command", "Write-Output ok"],
            tmp_dir=tmp_path,
            label="unit_sample",
            timeout=15.0,
        ),
    )
    assert len(captured_calls) == 1
    assert captured_calls[0]["args"] == [
        "pwsh",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        "Write-Output ok",
    ]
    call_kwargs = cast(dict[str, object], captured_calls[0]["kwargs"])
    assert "capture_output" not in call_kwargs
    assert call_kwargs["stdin"] is subprocess.DEVNULL
    assert call_kwargs["timeout"] == 15.0
    assert call_kwargs["check"] is False
    assert (tmp_path / "unit_sample.stdout.txt").is_file()
    assert (tmp_path / "unit_sample.stderr.txt").is_file()
    assert proc.returncode == 0
    assert "PS1_AST_OK\ufffd" in proc.stdout
    assert "err\ufffd" in proc.stderr


def test_local_sync_rejects_symlinked_bundle_changelog_and_json_before_steamcmd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """CR-03: Reject symlinked/escaped bundle files (CHANGELOG_*.md, JSONs) before SteamCMD."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "symlink_bundle",
        session_core_editions,
        nested_dist=True,
    )
    outside_secret = tmp_path / "outside_secret.txt"
    outside_secret.write_text("TOP_SECRET_DATA\n", encoding="utf-8")

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)
    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    steamcmd_invoked: list[list[str]] = []

    def tracking_runner(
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
        steamcmd_invoked.append(list(args))
        return subprocess.CompletedProcess(list(args), 0, "", "")

    real_is_symlink = Path.is_symlink
    real_resolve = Path.resolve

    def _make_fake_is_symlink(target: Path) -> object:
        def _fake(path_obj: Path) -> bool:
            return (real_resolve(path_obj) == target) or real_is_symlink(path_obj)

        return _fake

    # 1. Symlinked CHANGELOG_SUMMER.md must fail BEFORE SteamCMD upload is ever invoked
    target_cl = real_resolve(bundle_dir / "dist" / "changelogs" / "CHANGELOG_SUMMER.md")
    monkeypatch.setattr(Path, "is_symlink", _make_fake_is_symlink(target_cl))
    with pytest.raises(ValueError, match="Symlinked or junctioned Changelog"):
        run_local_workshop_sync(
            steamcmd_executable=steamcmd_exe,
            steam_username="local_maintainer",
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=bundle_dir,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            runner=tracking_runner,
        )
    assert steamcmd_invoked == []

    # 2. Containment escape (changelog resolving outside bundle root) is rejected before SteamCMD
    monkeypatch.setattr(Path, "is_symlink", real_is_symlink)

    def _fake_escape_resolve(path_obj: Path, strict: bool = False) -> Path:
        resolved = real_resolve(path_obj, strict=strict)
        if resolved == target_cl:
            return real_resolve(outside_secret)
        return resolved

    monkeypatch.setattr(Path, "resolve", _fake_escape_resolve)
    with pytest.raises(ValueError, match="escapes bundle directory"):
        run_local_workshop_sync(
            steamcmd_executable=steamcmd_exe,
            steam_username="local_maintainer",
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=bundle_dir,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            runner=tracking_runner,
        )
    monkeypatch.setattr(Path, "resolve", real_resolve)
    assert steamcmd_invoked == []

    # 3. Symlinked fetch_summary.json, prices.lock.json, and release_summary.json are rejected
    for fname, expected_label in (
        ("fetch_summary.json", "Fetch summary"),
        ("prices.lock.json", "Bundle prices lockfile"),
        ("release_summary.json", "Release summary"),
    ):
        target_file = real_resolve(bundle_dir / "dist" / fname)
        monkeypatch.setattr(Path, "is_symlink", _make_fake_is_symlink(target_file))
        with pytest.raises(ValueError, match=f"Symlinked or junctioned {expected_label}"):
            run_local_workshop_sync(
                steamcmd_executable=steamcmd_exe,
                steam_username="local_maintainer",
                summer_item_id=3111111111,
                target_edition="summer",
                bundle_dir=bundle_dir,
                state_path=state_path,
                baseline_dir=BASELINE_DIR,
                runner=tracking_runner,
            )
    assert steamcmd_invoked == []


def test_local_sync_and_cli_steamcmd_run_resolve_relative_steamcmd_executable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """CR-04: relative --steamcmd resolves to absolute path matching working_dir in cached_login."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    tools_dir = tmp_path / "tools" / "steamcmd"
    tools_dir.mkdir(parents=True)
    exe_file = tools_dir / "steamcmd.exe"
    exe_file.write_bytes(b"")
    monkeypatch.chdir(tmp_path)

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "rel_bundle",
        session_core_editions,
        nested_dist=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    recorded: list[tuple[list[str], str | None]] = []

    def _fake_runner(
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
        recorded.append((argv, str(cwd) if cwd is not None else None))
        if "+quit" in argv:
            return subprocess.CompletedProcess(argv, 0, "Steam Console Client\n", "")
        return subprocess.CompletedProcess(
            argv,
            0,
            "Logged in OK\nWorkshop item 3111111111\nCommitting update...Success.\n",
            "",
        )

    res = run_local_workshop_sync(
        steamcmd_executable=Path("tools/steamcmd/steamcmd.exe"),
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        target_edition="summer",
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path,
        baseline_dir=BASELINE_DIR,
        runner=_fake_runner,
    )
    assert res.ok is True
    assert len(recorded) == 2
    for argv, cwd_val in recorded:
        assert Path(argv[0]) == exe_file.resolve()
        assert cwd_val == str(tools_dir.resolve())

    # CLI publish steamcmd-run --auth-mode cached_login with relative --steamcmd
    recorded.clear()
    vdf_path = tmp_path / "workshop-summer.vdf"
    vdf_path.write_text(
        '"workshopitem"\n{\n'
        '\t"appid"\t\t"227300"\n'
        '\t"publishedfileid"\t\t"3111111111"\n'
        f'\t"contentfolder"\t\t"{str(tmp_path / "stage").replace(chr(92), chr(92) * 2)}"\n'
        '\t"changenote"\t\t"Weekly update"\n'
        "}\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("STEAM_USERNAME", "local_maintainer")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(publish_cmd_mod.subprocess, "run", _fake_runner)
    rc = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            "tools/steamcmd/steamcmd.exe",
            "--vdf",
            str(vdf_path),
            "--edition",
            "summer",
            "--publishedfileid",
            "3111111111",
            "--auth-mode",
            "cached_login",
            "--receipt-out",
            str(tmp_path / "rel-receipt.json"),
        ]
    )
    capsys.readouterr()
    assert rc == 0
    assert len(recorded) == 2
    for argv, cwd_val in recorded:
        assert Path(argv[0]) == exe_file.resolve()
        assert cwd_val == str(tools_dir.resolve())


def test_local_sync_total_failure_preserves_prices_lock_and_partial_failure_blocks_git_push(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """WR-01: total failure preserves prices.lock/git; partial failure never runs git push."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "wr01_bundle",
        session_core_editions,
        nested_dist=True,
    )
    repo_root = tmp_path / "repo"
    state_path = repo_root / "state" / "published.json"
    prices_lock_out = repo_root / "state" / "prices.lock.json"
    write_published_ledger(PublishedLedger(), state_path)
    original_lock_bytes = b'{"sentinel": "keep_me"}\n'
    prices_lock_out.write_bytes(original_lock_bytes)
    before_ledger = state_path.read_bytes()

    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    git_cmds: list[list[str]] = []

    def _all_fail_runner(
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
        cmd = list(args)
        if cmd[0] == "git":
            git_cmds.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        return subprocess.CompletedProcess(cmd, 5, "No cached credentials found\n", "")

    # 1. Total upload failure -> prices.lock.json NOT overwritten, ledger untouched, 0 git calls
    res_fail = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        runner=_all_fail_runner,
    )
    assert res_fail.ok is False
    assert res_fail.exit_code == 1
    assert res_fail.prices_lock_updated is False
    assert prices_lock_out.read_bytes() == original_lock_bytes
    assert state_path.read_bytes() == before_ledger
    assert res_fail.git_committed is False
    assert res_fail.git_pushed is False
    assert git_cmds == []

    # 2. Partial failure (Summer ok, Winter fails) -> commits Summer only, NEVER runs git push
    def _partial_fail_runner(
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
        cmd = list(args)
        if cmd[0] == "git":
            git_cmds.append(cmd)
            if cmd[1:4] == ["diff", "--cached", "--quiet"]:
                return subprocess.CompletedProcess(cmd, 1, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        if "workshop-summer.vdf" in script_text:
            return subprocess.CompletedProcess(
                cmd,
                0,
                "Logged in OK\nWorkshop item 3111111111\nCommitting update...Success.\n",
                "",
            )
        return subprocess.CompletedProcess(cmd, 5, "No cached credentials found\n", "")

    res_partial = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        runner=_partial_fail_runner,
    )
    assert res_partial.ok is False
    assert res_partial.exit_code == 1
    assert res_partial.git_committed is True
    assert res_partial.git_pushed is False
    assert all(cmd[:2] != ["git", "push"] for cmd in git_cmds)
    assert git_cmds[0][:3] == ["git", "add", "--"]
    assert "CHANGELOG_SUMMER.md" in git_cmds[0][3:]
    assert "CHANGELOG_WINTER.md" not in git_cmds[0][3:]


def test_cli_steamcmd_run_missing_edition_in_release_summary_returns_exit_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """WR-06: partial release_summary.json missing --edition returns exit 1 (no KeyError)."""
    from ets2_realism.cli import main

    partial_summary = PhaseAReleaseSummary(
        build_date="2026-11-20",
        force_run=False,
        any_changed=True,
        snapshots_changed=False,
        summer_changed=True,
        winter_changed=False,
        changed_editions=["summer"],
        editions={
            "summer": EditionReleaseResult(
                edition="summer",
                changed=True,
                snapshot_changed=False,
                package_version="1.62-2026.47",
                previous_package_version=None,
                payload_sha256="1" * 64,
                snapshot_sha256="2" * 64,
                workshop_dir=Path("dist/workshop/summer"),
                local_zip_path=Path("dist/local/summer.zip"),
                snapshot_path=Path("dist/snapshots/summer.json"),
                changelog_path=Path("CHANGELOG_SUMMER.md"),
                validation_ok=True,
            ),
        },
    )
    rs_path = tmp_path / "partial_release_summary.json"
    rs_path.write_text(
        json.dumps(partial_summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    vdf_path = tmp_path / "winter.vdf"
    vdf_path.write_text('"workshopitem"\n{\n}\n', encoding="utf-8")
    monkeypatch.setenv("STEAM_USERNAME", "local_user")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    rc = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(tmp_path / "steamcmd.exe"),
            "--vdf",
            str(vdf_path),
            "--edition",
            "winter",
            "--publishedfileid",
            "3222222222",
            "--auth-mode",
            "cached_login",
            "--release-summary",
            str(rs_path),
            "--receipt-out",
            str(tmp_path / "winter-receipt.json"),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 1
    assert "Release summary is missing edition 'winter'" in cap.err


def test_local_sync_partial_release_summary_raises_value_error_not_key_error(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """WR-06: partial release_summary.json raises clean ValueError when targeted edition missing."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "partial_rs_bundle",
        session_core_editions,
        nested_dist=True,
    )
    rs_path = bundle_dir / "dist" / "release_summary.json"
    raw_rs = json.loads(rs_path.read_text("utf-8"))
    del raw_rs["editions"]["winter"]
    rs_path.write_text(json.dumps(raw_rs, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    with pytest.raises(ValueError, match="Release summary is missing edition 'winter'"):
        run_local_workshop_sync(
            summer_item_id=3111111111,
            winter_item_id=3222222222,
            bundle_dir=bundle_dir,
            target_edition="all",
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
        )

    # Targeting only the present edition succeeds cleanly without KeyError
    res_summer = run_local_workshop_sync(
        summer_item_id=3111111111,
        bundle_dir=bundle_dir,
        target_edition="summer",
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    assert res_summer.ok is True
    assert res_summer.editions["summer"].status == "dry_run_prepared"
    assert res_summer.editions["winter"].status == "skipped_not_targeted"


def test_local_sync_dry_run_without_item_ids_and_unchanged_without_steamcmd(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """WR-07: dry-run works without item IDs; unchanged non-dry-run works without steamcmd."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync

    bundle_dir, release_summary = _stage_fake_bundle(
        tmp_path / "wr07_bundle",
        session_core_editions,
        nested_dist=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    # 1. Standalone dry-run without item IDs, steamcmd, or username succeeds cleanly
    dry_res = run_local_workshop_sync(
        bundle_dir=bundle_dir,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    assert dry_res.ok is True
    assert dry_res.exit_code == 0
    assert dry_res.editions["summer"].status == "dry_run_prepared"
    assert dry_res.editions["summer"].publishedfileid is None
    assert dry_res.editions["winter"].status == "dry_run_prepared"
    assert dry_res.editions["winter"].publishedfileid is None

    # 2. Non-dry-run with changed edition still requires steamcmd/username/item ID
    with pytest.raises(ValueError, match="steamcmd_executable is required"):
        run_local_workshop_sync(
            summer_item_id=3111111111,
            target_edition="summer",
            bundle_dir=bundle_dir,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=False,
        )

    # 3. Non-dry-run when all targeted editions are already unchanged needs no steamcmd
    synced_editions: dict[Season, PublishedEditionState] = {}
    for edition in ("summer", "winter"):
        ed_key: Season = edition
        cand = release_summary.editions[ed_key].candidate_state
        assert cand is not None
        synced_editions[ed_key] = cand
    write_published_ledger(PublishedLedger(editions=synced_editions), state_path)

    noop_res = run_local_workshop_sync(
        bundle_dir=bundle_dir,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
    )
    assert noop_res.ok is True
    assert noop_res.exit_code == 0
    assert noop_res.editions["summer"].status == "skipped_unchanged"
    assert noop_res.editions["winter"].status == "skipped_unchanged"


def _make_steam_web_api_json_response(
    publishedfileid: int,
    *,
    result: int = 1,
    time_updated: int | None = 1_700_000_000,
) -> bytes:
    item: dict[str, object] = {
        "publishedfileid": str(publishedfileid),
        "result": result,
    }
    if time_updated is not None:
        item["time_updated"] = time_updated
    return json.dumps({"response": {"publishedfiledetails": [item]}}).encode("utf-8")


def _make_success_steamcmd_runner(
    *,
    summer_item_id: int = 3111111111,
    winter_item_id: int = 3222222222,
):
    def _runner(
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
        cmd = list(args)
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        runscript_path = Path(cmd[cmd.index("+runscript") + 1])
        script_text = runscript_path.read_text("utf-8")
        item_id = summer_item_id if "workshop-summer.vdf" in script_text else winter_item_id
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nWorkshop item {item_id}\nCommitting update...Success.\n",
            "",
        )

    return _runner


def test_local_sync_smoke_probe_summary_fields_validation_and_canonical_json(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """D-14: LocalSyncSummary flags, strict-without-probe ValueError, and canonical JSON."""
    from ets2_realism.publish.local_sync import (
        run_local_workshop_sync,
        serialize_local_sync_summary_bytes,
    )

    clean_bundle, _ = _stage_fake_bundle(
        tmp_path / "clean_bundle",
        session_core_editions,
        nested_dist=True,
    )
    corrupt_bundle, _ = _stage_fake_bundle(
        tmp_path / "corrupt_bundle",
        session_core_editions,
        nested_dist=True,
        corrupt_summer_manifest=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    with pytest.raises(ValueError, match="strict_smoke_probe=True requires smoke_probe=True"):
        run_local_workshop_sync(
            summer_item_id=3111111111,
            bundle_dir=clean_bundle,
            state_path=state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
            smoke_probe=False,
            strict_smoke_probe=True,
        )

    # Default Python call keeps smoke_probe=False and strict_smoke_probe=False
    default_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=clean_bundle,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    assert default_summary.smoke_probe is False
    assert default_summary.strict_smoke_probe is False

    # Gate-blocked return preserves smoke_probe & strict_smoke_probe in canonical JSON
    blocked_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=corrupt_bundle,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        strict_smoke_probe=True,
    )
    assert blocked_summary.exit_code == 2
    assert blocked_summary.ok is False
    assert blocked_summary.smoke_probe is True
    assert blocked_summary.strict_smoke_probe is True

    raw_bytes = serialize_local_sync_summary_bytes(blocked_summary)
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_bytes
    assert raw_bytes.endswith(b"\n")
    parsed = json.loads(raw_bytes.decode("utf-8"))
    assert parsed["smoke_probe"] is True
    assert parsed["strict_smoke_probe"] is True
    assert list(parsed.keys()) == sorted(parsed.keys())


def test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """D-10: zero HTTP probe calls on dry-run, blocked gate, skipped_unchanged, not targeted."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    clean_bundle, release_summary = _stage_fake_bundle(
        tmp_path / "clean_bundle",
        session_core_editions,
        nested_dist=True,
    )
    corrupt_bundle, _ = _stage_fake_bundle(
        tmp_path / "corrupt_bundle",
        session_core_editions,
        nested_dist=True,
        corrupt_summer_manifest=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    http_calls: list[bytes] = []

    def fail_if_called_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, headers, timeout_seconds)
        http_calls.append(body)
        raise AssertionError(f"Unexpected outbound Steam Web API call: {body!r}")

    # 1. --dry-run
    dry_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=clean_bundle,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        smoke_probe=True,
        smoke_probe_transport=fail_if_called_transport,
    )
    assert dry_summary.ok is True
    assert dry_summary.exit_code == 0
    assert dry_summary.smoke_probe is True
    assert http_calls == []

    # 2. Gate-blocked (exit_code=2)
    blocked_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=corrupt_bundle,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        smoke_probe_transport=fail_if_called_transport,
    )
    assert blocked_summary.exit_code == 2
    assert http_calls == []

    # 3. skipped_unchanged (both editions already synced)
    synced_editions: dict[Season, PublishedEditionState] = {}
    for edition in ("summer", "winter"):
        ed_key: Season = edition
        cand = release_summary.editions[ed_key].candidate_state
        assert cand is not None
        synced_editions[ed_key] = cand
    write_published_ledger(PublishedLedger(editions=synced_editions), state_path)

    unchanged_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=clean_bundle,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        smoke_probe_transport=fail_if_called_transport,
    )
    assert unchanged_summary.ok is True
    assert unchanged_summary.editions["summer"].status == "skipped_unchanged"
    assert unchanged_summary.editions["winter"].status == "skipped_unchanged"
    assert http_calls == []

    # 4. skipped_not_targeted (summer unchanged, winter changed -> target summer -> 0 calls)
    only_summer_synced: dict[Season, PublishedEditionState] = {
        "summer": synced_editions["summer"],
    }
    write_published_ledger(PublishedLedger(editions=only_summer_synced), state_path)
    not_targeted_summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        target_edition="summer",
        bundle_dir=clean_bundle,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        smoke_probe_transport=fail_if_called_transport,
    )
    assert not_targeted_summary.ok is True
    assert not_targeted_summary.editions["summer"].status == "skipped_unchanged"
    assert not_targeted_summary.editions["winter"].status == "skipped_not_targeted"
    assert http_calls == []

    # 5. Targeting summer when both changed queries ONLY summer item ID, never winter
    write_published_ledger(PublishedLedger(), state_path)
    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")
    queried_bodies: list[str] = []
    summer_ticks = iter([1_700_000_000, 1_700_000_050])

    def summer_only_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, headers, timeout_seconds)
        decoded = body.decode("ascii")
        queried_bodies.append(decoded)
        assert "3111111111" in decoded
        assert "3222222222" not in decoded
        ts = next(summer_ticks)
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_make_steam_web_api_json_response(3111111111, result=1, time_updated=ts),
        )

    summer_only_res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        target_edition="summer",
        bundle_dir=clean_bundle,
        state_path=state_path,
        prices_lock_out_path=tmp_path / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path / "cl_summer",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        smoke_probe_transport=summer_only_transport,
        runner=_make_success_steamcmd_runner(),
        sleeper=lambda _s: None,
    )
    assert summer_only_res.ok is True
    assert summer_only_res.editions["summer"].status == "uploaded"
    assert summer_only_res.editions["winter"].status == "skipped_not_targeted"
    assert len(queried_bodies) == 2


def test_local_sync_smoke_probe_warn_by_default_vs_strict_partial_edition_isolation(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """D-13: warn-only advances ledger; strict mode isolates failed edition & advances verified."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    bundle_dir, release_summary = _stage_fake_bundle(
        tmp_path / "multi_bundle",
        session_core_editions,
        nested_dist=True,
    )
    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    # Part A: Warn-by-default (Summer stale_timestamp, Winter inaccessible_or_private) -> ok=True
    warn_state_path = tmp_path / "warn_repo" / "state" / "published.json"
    write_published_ledger(PublishedLedger(), warn_state_path)

    def warn_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, headers, timeout_seconds)
        decoded = body.decode("ascii")
        if "3111111111" in decoded:
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_make_steam_web_api_json_response(
                    3111111111, result=1, time_updated=1_700_000_000
                ),
            )
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_make_steam_web_api_json_response(3222222222, result=9, time_updated=None),
        )

    warn_summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=warn_state_path,
        prices_lock_out_path=tmp_path / "warn_repo" / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path / "warn_repo",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        strict_smoke_probe=False,
        smoke_probe_transport=warn_transport,
        runner=_make_success_steamcmd_runner(),
        sleeper=lambda _s: None,
    )
    assert warn_summary.ok is True
    assert warn_summary.exit_code == 0
    assert warn_summary.smoke_probe is True
    assert warn_summary.strict_smoke_probe is False
    assert warn_summary.editions["summer"].status == "uploaded"
    assert warn_summary.editions["winter"].status == "uploaded"
    summer_warn_receipt = warn_summary.editions["summer"].receipt
    winter_warn_receipt = warn_summary.editions["winter"].receipt
    assert summer_warn_receipt is not None and summer_warn_receipt.smoke_probe is not None
    assert winter_warn_receipt is not None and winter_warn_receipt.smoke_probe is not None
    assert summer_warn_receipt.ok is True
    assert summer_warn_receipt.smoke_probe.status == "stale_timestamp"
    assert winter_warn_receipt.ok is True
    assert winter_warn_receipt.smoke_probe.status == "inaccessible_or_private"
    warn_ledger = load_published_ledger(warn_state_path)
    assert (
        warn_ledger.editions["summer"].payload_sha256
        == release_summary.editions["summer"].payload_sha256
    )
    assert (
        warn_ledger.editions["winter"].payload_sha256
        == release_summary.editions["winter"].payload_sha256
    )

    # Part B: Strict mode partial-edition isolation (Summer stale fails, Winter verifies & advances)
    strict_state_path = tmp_path / "strict_repo" / "state" / "published.json"
    prior_summer = PublishedEditionState(
        anchor_date="2026-10-01",
        baseline_game_version="1.62.3.3s",
        country_count=36,
        file_count=76,
        package_version="1.62-2026.40",
        payload_sha256="0" * 64,
        snapshot_sha256="9" * 64,
    )
    write_published_ledger(PublishedLedger(editions={"summer": prior_summer}), strict_state_path)

    winter_ticks = iter([1_700_000_100, 1_700_000_250])

    def strict_partial_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, headers, timeout_seconds)
        decoded = body.decode("ascii")
        if "3111111111" in decoded:
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_make_steam_web_api_json_response(
                    3111111111, result=1, time_updated=1_700_000_000
                ),
            )
        ts = next(winter_ticks)
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_make_steam_web_api_json_response(3222222222, result=1, time_updated=ts),
        )

    strict_summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=strict_state_path,
        prices_lock_out_path=tmp_path / "strict_repo" / "state" / "prices.lock.json",
        changelogs_out_dir=tmp_path / "strict_repo",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        strict_smoke_probe=True,
        smoke_probe_transport=strict_partial_transport,
        runner=_make_success_steamcmd_runner(),
        sleeper=lambda _s: None,
    )
    assert strict_summary.ok is False
    assert strict_summary.exit_code == 1
    assert strict_summary.smoke_probe is True
    assert strict_summary.strict_smoke_probe is True
    assert strict_summary.editions["summer"].status == "failed"
    assert strict_summary.editions["winter"].status == "uploaded"

    summer_strict_receipt = strict_summary.editions["summer"].receipt
    winter_strict_receipt = strict_summary.editions["winter"].receipt
    assert summer_strict_receipt is not None and summer_strict_receipt.smoke_probe is not None
    assert winter_strict_receipt is not None and winter_strict_receipt.smoke_probe is not None
    assert summer_strict_receipt.ok is False
    assert summer_strict_receipt.success_confirmed is True
    assert summer_strict_receipt.publishedfileid_confirmed is True
    assert summer_strict_receipt.vdf_publishedfileid_matched is True
    assert summer_strict_receipt.smoke_probe.status == "stale_timestamp"
    assert summer_strict_receipt.smoke_probe.strict is True
    assert summer_strict_receipt.smoke_probe.verified is False
    assert winter_strict_receipt.ok is True
    assert winter_strict_receipt.smoke_probe.status == "verified"
    assert winter_strict_receipt.smoke_probe.verified is True

    assert strict_summary.finalization is not None
    assert strict_summary.finalization.advanced_editions == ["winter"]
    assert "summer" in strict_summary.finalization.failed_editions
    assert "summer" in strict_summary.finalization.retained_editions

    strict_ledger = load_published_ledger(strict_state_path)
    assert strict_ledger.editions["summer"].payload_sha256 == "0" * 64
    assert (
        strict_ledger.editions["winter"].payload_sha256
        == release_summary.editions["winter"].payload_sha256
    )


def test_render_local_sync_summary_text_smoke_probe_telemetry_and_omission_parity(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """D-15: render_local_sync_summary_text appends compact smoke_probe token and omits if None."""
    from ets2_realism.publish.local_sync import (
        render_local_sync_summary_text,
        run_local_workshop_sync,
        serialize_local_sync_summary_bytes,
    )
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "text_bundle",
        session_core_editions,
        nested_dist=True,
    )
    steamcmd_exe = tmp_path / "steamcmd.exe"
    steamcmd_exe.write_bytes(b"")

    # Disabled smoke_probe -> omitted cleanly from edition lines
    disabled_state = tmp_path / "disabled_state.json"
    write_published_ledger(PublishedLedger(), disabled_state)
    disabled_summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=disabled_state,
        prices_lock_out_path=tmp_path / "disabled_prices.lock.json",
        changelogs_out_dir=tmp_path / "disabled_cl",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=False,
        runner=_make_success_steamcmd_runner(),
    )
    disabled_text = render_local_sync_summary_text(disabled_summary)
    assert "\r" not in disabled_text
    assert disabled_text.endswith("\n")
    assert "smoke_probe=" not in disabled_text

    # Enabled smoke_probe: Summer verified (pre->post), Winter inaccessible_or_private (none->none)
    enabled_state = tmp_path / "enabled_state.json"
    write_published_ledger(PublishedLedger(), enabled_state)
    summer_ticks = iter([1_700_000_000, 1_700_000_075])

    def mixed_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, headers, timeout_seconds)
        decoded = body.decode("ascii")
        if "3111111111" in decoded:
            ts = next(summer_ticks)
            return SteamWebApiResponse(
                status_code=200,
                headers={},
                body=_make_steam_web_api_json_response(3111111111, result=1, time_updated=ts),
            )
        return SteamWebApiResponse(
            status_code=200,
            headers={},
            body=_make_steam_web_api_json_response(3222222222, result=9, time_updated=None),
        )

    enabled_summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        bundle_dir=bundle_dir,
        state_path=enabled_state,
        prices_lock_out_path=tmp_path / "enabled_prices.lock.json",
        changelogs_out_dir=tmp_path / "enabled_cl",
        baseline_dir=BASELINE_DIR,
        dry_run=False,
        smoke_probe=True,
        smoke_probe_transport=mixed_transport,
        runner=_make_success_steamcmd_runner(),
        sleeper=lambda _s: None,
    )
    enabled_text = render_local_sync_summary_text(enabled_summary)
    assert "\r" not in enabled_text
    assert enabled_text.endswith("\n")
    assert "smoke_probe=verified(1700000000->1700000075, attempts=1)" in enabled_text
    assert "smoke_probe=inaccessible_or_private(none->none, attempts=1)" in enabled_text

    json_bytes = serialize_local_sync_summary_bytes(enabled_summary)
    assert not json_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in json_bytes
    assert json_bytes.endswith(b"\n")
    payload = json.loads(json_bytes.decode("utf-8"))
    assert payload["smoke_probe"] is True
    assert payload["strict_smoke_probe"] is False
    assert payload["editions"]["summer"]["receipt"]["smoke_probe"]["status"] == "verified"
    assert (
        payload["editions"]["winter"]["receipt"]["smoke_probe"]["status"]
        == "inaccessible_or_private"
    )


def _write_valid_v1_bundle_snapshots(
    snapshots_dir: Path,
    *,
    editions: Sequence[Season] = ("summer", "winter"),
    fuel_eur: float = 1.65,
) -> dict[Season, str]:
    """Write schema_version=1 RealismSnapshot JSON files and SHA256SUMS.txt."""
    from ets2_realism.registry.loader import serialize_registry_json_bytes
    from ets2_realism.registry.models import LaneSpeedOverride
    from ets2_realism.registry.snapshot import (
        RealismSnapshot,
        RealismSnapshotCountry,
        RealismSnapshotFuel,
    )

    snapshots_dir.mkdir(parents=True, exist_ok=True)
    lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="expressway", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="motorway", limit=130, urban_limit=80),
    ]
    truck_lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=60, urban_limit=50, max_limit=60),
        LaneSpeedOverride(lane_speed_class="expressway", limit=80, urban_limit=50, max_limit=80),
        LaneSpeedOverride(lane_speed_class="motorway", limit=80, urban_limit=80, max_limit=80),
    ]
    digests: dict[Season, str] = {}
    sum_lines: list[str] = []
    for edition in editions:
        snapshot = RealismSnapshot(
            schema_version=1,
            edition=edition,
            anchor_date="2026-07-15" if edition == "summer" else "2026-01-15",
            baseline_game_version="1.62.3.3s",
            countries={
                "DE": RealismSnapshotCountry(
                    iso2="DE",
                    iso3="deu",
                    ets2_slug="germany",
                    iana_timezone="Europe/Berlin",
                    time_zone=120 if edition == "summer" else 60,
                    time_zone_name="@@tz_cest@@" if edition == "summer" else "CET",
                    observes_dst=True,
                    lights_mandatory=False,
                    driving_tired_offence=True,
                    imperial_units=False,
                    mass_limit_per_axle_count=[18000, 26000, 36000, 40000, 40000],
                    speed_limits={"car": lanes, "truck": truck_lanes, "bus": truck_lanes},
                    fuel=RealismSnapshotFuel(
                        currency="EUR",
                        eur_per_liter=fuel_eur,
                        local_prices={"diesel": fuel_eur},
                        source="ec_wob",
                    ),
                )
            },
        )
        snap_name = f"realism-snapshot-{edition}.json"
        raw = serialize_registry_json_bytes(snapshot)
        (snapshots_dir / snap_name).write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        digests[edition] = digest
        sum_lines.append(f"{digest}  {snap_name}\n")

    sum_lines.sort(key=lambda line: line.split("  ", 1)[1])
    (snapshots_dir / "SHA256SUMS.txt").write_bytes("".join(sum_lines).encode("utf-8"))
    return digests


_SYNTHETIC_PM_GEORGIA_SUI = (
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


def _create_promods_workshop_tree(
    base_core_workshop_dir: Path,
    dest_dir: Path,
    *,
    package_version: str | None = None,
) -> tuple[Path, int]:
    """Clone a Core Workshop tree into a valid ProMods Workshop tree."""
    from ets2_realism.sii.document import SiiDocument

    workshop_dir = clone_workshop(base_core_workshop_dir, dest_dir)
    country_dir = workshop_dir / "universal" / "def" / "country"
    uk_sui_path = country_dir / "uk.sui"
    uk_text = uk_sui_path.read_text("utf-8")
    insert_idx = uk_text.rfind("}")
    uk_patched = (
        uk_text[:insert_idx]
        + '\tregions[]: "scotland"\n'
        + '\tregions[]: "wales"\n'
        + uk_text[insert_idx:]
    )
    uk_sui_path.write_bytes(uk_patched.encode("utf-8"))
    (country_dir / "georgia.sui").write_bytes(_SYNTHETIC_PM_GEORGIA_SUI.encode("utf-8"))
    georgia_spd_dir = country_dir / "georgia"
    georgia_spd_dir.mkdir(parents=True, exist_ok=True)
    (georgia_spd_dir / "speed_limits.sii").write_bytes(
        (country_dir / "germany" / "speed_limits.sii").read_bytes()
    )
    if package_version is not None:
        manifest_path = workshop_dir / "universal" / "manifest.sii"
        doc = SiiDocument.parse(manifest_path.read_bytes(), require_siinunit=True)
        mod_unit = doc.get_unit(class_name="mod_package")
        assert mod_unit is not None
        attr = mod_unit.get_scalar("package_version")
        assert attr is not None
        doc.update_attribute_value(attr, f'"{package_version}"')
        manifest_path.write_bytes(doc.to_bytes())
    file_count = sum(1 for p in workshop_dir.rglob("*") if p.is_file())
    return workshop_dir, file_count


def test_local_workshop_sync_all_scope_four_editions_order_and_snapshots_guard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-04, D-06, T-17-10): 4-edition order, ledgers, rendering & snapshots guard."""
    from ets2_realism.publish.local_sync import (
        LocalSyncScope,
        render_local_sync_summary_text,
        run_local_workshop_sync,
        serialize_local_sync_summary_bytes,
    )
    from ets2_realism.publish.promods_sync import (
        ProModsBuildOutput,
        load_local_promods_ledger,
    )

    scope_val: LocalSyncScope = "all"
    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "four_ed_bundle",
        session_core_editions,
        nested_dist=True,
    )
    _write_valid_v1_bundle_snapshots(bundle_dir / "dist" / "snapshots")

    repo_root = tmp_path / "repo"
    core_state_path = repo_root / "state" / "published.json"
    promods_state_path = repo_root / "state" / "promods_published.local.json"
    prices_lock_out = repo_root / "state" / "prices.lock.json"
    receipts_dir = tmp_path / "receipts"
    write_published_ledger(PublishedLedger(), core_state_path)

    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")

    upload_order: list[tuple[str, Season]] = []

    def fake_promods_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, baseline_dir
        assert require_all_packs is True
        ver = package_version or "1.62-2026.47"
        ws_dir, file_count = _create_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
            package_version=ver,
        )
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=[
                "promods_eu_def",
                "promods_tgs_defmap",
                "promods_me_defmap",
                "promods_ma_defmap",
            ],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def four_edition_runner(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        if "workshop-summer.vdf" in script_text:
            upload_order.append(("core", "summer"))
            item = "3111111111"
        elif "workshop-winter.vdf" in script_text:
            upload_order.append(("core", "winter"))
            item = "3222222222"
        elif "promods_summer.vdf" in script_text:
            upload_order.append(("promods", "summer"))
            item = "3846827813"
        elif "promods_winter.vdf" in script_text:
            upload_order.append(("promods", "winter"))
            item = "3846828948"
        else:
            raise AssertionError(f"Unexpected runscript: {script_text}")
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope=scope_val,
        bundle_dir=bundle_dir,
        state_path=core_state_path,
        promods_state_path=promods_state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        receipts_dir=receipts_dir,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        promods_builder=fake_promods_builder,
        temp_root=tmp_path / "temp_four_ed",
        runner=four_edition_runner,
    )

    assert summary.ok is True
    assert summary.exit_code == 0
    assert summary.sync_scope == "all"
    assert summary.bundle_dir == bundle_dir.resolve()
    assert summary.gate_report is not None and summary.gate_report.allow is True
    assert upload_order == [
        ("core", "summer"),
        ("core", "winter"),
        ("promods", "summer"),
        ("promods", "winter"),
    ]
    assert list(summary.editions.keys()) == ["summer", "winter"]
    assert summary.editions["summer"].status == "uploaded"
    assert summary.editions["winter"].status == "uploaded"
    assert list(summary.promods_editions.keys()) == ["summer", "winter"]
    assert summary.promods_editions["summer"].status == "uploaded"
    assert summary.promods_editions["winter"].status == "uploaded"
    assert summary.promods_editions["summer"].publishedfileid == 3846827813
    assert summary.promods_editions["winter"].publishedfileid == 3846828948
    assert summary.promods_finalization is not None
    assert summary.promods_finalization.wrote_ledger is True
    assert (receipts_dir / "promods-summer-receipt.json").is_file()
    assert (receipts_dir / "promods-winter-receipt.json").is_file()

    pm_ledger = load_local_promods_ledger(promods_state_path, missing_ok=False)
    assert set(pm_ledger.editions.keys()) == {"summer", "winter"}
    assert pm_ledger.editions["summer"].package_version == "1.62-2026.47"

    rendered = render_local_sync_summary_text(summary)
    assert "\r" not in rendered
    assert rendered.endswith("\n")
    assert "Editions:" in rendered
    assert "ProMods Editions:" in rendered
    assert "ProMods Ledger:" in rendered
    assert rendered.index("Editions:") < rendered.index("ProMods Editions:")
    assert "3846827813" in rendered
    assert "3846828948" in rendered

    raw_json = serialize_local_sync_summary_bytes(summary)
    parsed = json.loads(raw_json.decode("utf-8"))
    assert parsed["sync_scope"] == "all"
    assert set(parsed["promods_editions"].keys()) == {"summer", "winter"}

    # T-17-10: symlinked/junctioned bundle dist/snapshots/ is rejected fail-closed
    snaps_dir = (bundle_dir / "dist" / "snapshots").resolve()
    real_is_symlink = Path.is_symlink
    real_resolve = Path.resolve

    def _fake_snaps_symlink(path_obj: Path) -> bool:
        return (real_resolve(path_obj) == snaps_dir) or real_is_symlink(path_obj)

    monkeypatch.setattr(Path, "is_symlink", _fake_snaps_symlink)
    with pytest.raises(ValueError, match="Snapshots directory"):
        run_local_workshop_sync(
            sync_scope="all",
            bundle_dir=bundle_dir,
            state_path=core_state_path,
            promods_state_path=promods_state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
            promods_builder=fake_promods_builder,
        )


def test_local_workshop_sync_promods_only_standalone_and_with_bundle_dir(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-08, D-11): standalone sync_scope='promods' with/without bundle_dir."""
    from ets2_realism.publish.local_sync import (
        render_local_sync_summary_text,
        run_local_workshop_sync,
    )
    from ets2_realism.publish.promods_sync import ProModsBuildOutput

    core_state_path = tmp_path / "repo" / "state" / "published.json"
    promods_state_path = tmp_path / "repo" / "state" / "promods_published.local.json"
    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")

    gh_cmds: list[list[str]] = []

    def fake_promods_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
        ver = package_version or "1.62-2026.52"
        ws_dir, file_count = _create_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
            package_version=ver,
        )
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=["promods_eu_def"],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel"],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def standalone_runner(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if cmd[0] == "gh":
            gh_cmds.append(cmd)
            dl_dir = Path(cmd[cmd.index("--dir") + 1])
            _write_valid_v1_bundle_snapshots(dl_dir)
            return subprocess.CompletedProcess(cmd, 0, "ok\n", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        item = "3846827813" if "promods_summer.vdf" in script_text else "3846828948"
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    # 1. Standalone without bundle_dir uses gh release download snapshots-latest
    res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="promods",
        bundle_dir=None,
        state_path=core_state_path,
        promods_state_path=promods_state_path,
        baseline_dir=BASELINE_DIR,
        promods_builder=fake_promods_builder,
        runner=standalone_runner,
    )
    assert res.ok is True
    assert res.exit_code == 0
    assert res.sync_scope == "promods"
    assert res.bundle_dir is None
    assert res.gate_report is None
    assert res.finalization is None
    assert res.editions["summer"].status == "skipped_not_targeted"
    assert res.editions["winter"].status == "skipped_not_targeted"
    assert res.promods_editions["summer"].status == "uploaded"
    assert res.promods_editions["winter"].status == "uploaded"
    assert len(gh_cmds) == 1
    assert gh_cmds[0][:4] == ["gh", "release", "download", "snapshots-latest"]

    text = render_local_sync_summary_text(res)
    assert "Gate verdict: SKIPPED (promods-only)" in text
    assert "ProMods Editions:" in text
    assert "ProMods Ledger:" in text

    # 2. sync_scope="promods" WITH bundle_dir uses bundle snapshots + build_date (zero gh calls)
    gh_cmds.clear()
    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "pm_with_bundle",
        session_core_editions,
        nested_dist=True,
    )
    _write_valid_v1_bundle_snapshots(bundle_dir / "dist" / "snapshots")
    res_bundle = run_local_workshop_sync(
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="promods",
        bundle_dir=bundle_dir,
        state_path=core_state_path,
        promods_state_path=tmp_path / "repo" / "state" / "promods_bundle.local.json",
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        promods_builder=fake_promods_builder,
        runner=standalone_runner,
    )
    assert res_bundle.ok is True
    assert res_bundle.bundle_dir == bundle_dir.resolve()
    assert res_bundle.gate_report is None
    assert res_bundle.editions["summer"].status == "skipped_not_targeted"
    assert res_bundle.promods_editions["summer"].status == "dry_run_prepared"
    assert res_bundle.promods_editions["summer"].package_version == "1.62-2026.47"
    assert gh_cmds == []


def test_local_workshop_sync_pairwise_distinct_four_item_ids_and_preconditions(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-06, D-15, T-17-08): reject duplicate 4-ID pairs; accept adjacent distinct."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync
    from ets2_realism.publish.promods_sync import ProModsBuildOutput

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "ids_bundle",
        session_core_editions,
        nested_dist=True,
    )
    _write_valid_v1_bundle_snapshots(bundle_dir / "dist" / "snapshots")
    core_state_path = tmp_path / "state" / "published.json"
    promods_state_path = tmp_path / "state" / "promods_published.local.json"
    write_published_ledger(PublishedLedger(), core_state_path)

    def ok_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
        ver = package_version or "1.62-2026.47"
        ws_dir, file_count = _create_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
            package_version=ver,
        )
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=["promods_eu_def"],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel"],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    # Every duplicate pair across all 4 IDs must fail upfront with ValueError
    duplicate_cases: list[tuple[int | None, int | None, int | None, int | None]] = [
        (100, 100, None, None),
        (100, None, 100, None),
        (100, None, None, 100),
        (None, 200, 200, None),
        (None, 200, None, 200),
        (None, None, 300, 300),
    ]
    for s_id, w_id, pm_s_id, pm_w_id in duplicate_cases:
        with pytest.raises(ValueError, match="distinct"):
            run_local_workshop_sync(
                sync_scope="all",
                summer_item_id=s_id,
                winter_item_id=w_id,
                promods_summer_item_id=pm_s_id,
                promods_winter_item_id=pm_w_id,
                bundle_dir=bundle_dir,
                state_path=core_state_path,
                promods_state_path=promods_state_path,
                baseline_dir=BASELINE_DIR,
                dry_run=True,
                promods_builder=ok_builder,
            )

    # Non-positive or bool ProMods item IDs rejected cleanly
    for bad_id in (0, -5, True):
        with pytest.raises(ValueError, match="positive integer"):
            run_local_workshop_sync(
                sync_scope="promods",
                promods_summer_item_id=bad_id,  # type: ignore[arg-type]
                bundle_dir=bundle_dir,
                state_path=core_state_path,
                promods_state_path=promods_state_path,
                baseline_dir=BASELINE_DIR,
                dry_run=True,
                promods_builder=ok_builder,
            )

    # Missing promods_builder when sync_scope includes ProMods raises ValueError
    with pytest.raises(ValueError, match="promods_builder"):
        run_local_workshop_sync(
            sync_scope="promods",
            promods_summer_item_id=102,
            promods_winter_item_id=103,
            bundle_dir=bundle_dir,
            state_path=core_state_path,
            promods_state_path=promods_state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
            promods_builder=None,
        )

    # Colliding promods_state_path == state_path rejected upfront
    with pytest.raises(ValueError, match=r"published\.json|Core ledger path"):
        run_local_workshop_sync(
            sync_scope="all",
            summer_item_id=100,
            winter_item_id=101,
            promods_summer_item_id=102,
            promods_winter_item_id=103,
            bundle_dir=bundle_dir,
            state_path=core_state_path,
            promods_state_path=core_state_path,
            baseline_dir=BASELINE_DIR,
            dry_run=True,
            promods_builder=ok_builder,
        )

    # Adjacent distinct positive IDs (100, 101, 102, 103) are accepted cleanly
    res_adj = run_local_workshop_sync(
        sync_scope="all",
        summer_item_id=100,
        winter_item_id=101,
        promods_summer_item_id=102,
        promods_winter_item_id=103,
        bundle_dir=bundle_dir,
        state_path=core_state_path,
        promods_state_path=promods_state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
        promods_builder=ok_builder,
    )
    assert res_adj.ok is True
    assert res_adj.editions["summer"].publishedfileid == 100
    assert res_adj.editions["winter"].publishedfileid == 101
    assert res_adj.promods_editions["summer"].publishedfileid == 102
    assert res_adj.promods_editions["winter"].publishedfileid == 103


def test_publish_barrel_exports_phase17_symbols_in_ruf022_order() -> None:
    """Verify ets2_realism.publish exports all Phase 17 symbols in strict RUF022 3-group order."""
    import ets2_realism.publish as publish_pkg

    expected_phase17 = {
        "DEFAULT_PROMODS_STATE_PATH",
        "DEFAULT_SNAPSHOTS_RELEASE_TAG",
        "LocalProModsEditionState",
        "LocalProModsFinalizationResult",
        "LocalProModsLedger",
        "LocalSyncProModsEditionOutcome",
        "LocalSyncScope",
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
    }
    assert expected_phase17 <= set(publish_pkg.__all__)
    assert len(publish_pkg.__all__) == len(set(publish_pkg.__all__))
    assert publish_pkg.__all__ == sorted(
        publish_pkg.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
    for name in expected_phase17:
        assert hasattr(publish_pkg, name), f"Missing barrel attribute {name!r}"


def test_local_workshop_sync_four_edition_all_scope_and_bidirectional_isolation(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-07, D-09): gate exit 2 blocks all 4; bidirectional Core/ProMods isolation."""
    from ets2_realism.publish.local_sync import run_local_workshop_sync
    from ets2_realism.publish.promods_sync import (
        ProModsBuildOutput,
        load_local_promods_ledger,
    )

    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")

    # --- 1. Blocked Core anomaly gate -> exit_code=2 BEFORE any of the 4 editions builds/uploads
    blocked_bundle, _ = _stage_fake_bundle(
        tmp_path / "blocked_all_bundle",
        session_core_editions,
        nested_dist=True,
        fetch_payload=_clean_fetch_summary_payload(ok=False, eu_tier1=0),
    )
    _write_valid_v1_bundle_snapshots(blocked_bundle / "dist" / "snapshots")
    blocked_core_state = tmp_path / "blocked_repo" / "state" / "published.json"
    blocked_pm_state = tmp_path / "blocked_repo" / "state" / "promods_published.local.json"
    write_published_ledger(PublishedLedger(), blocked_core_state)
    before_blocked_core = blocked_core_state.read_bytes()

    blocked_builder_calls: list[Season] = []
    blocked_runner_calls: list[list[str]] = []

    def never_called_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del out_dir, mod_dir, snapshot_path, checksums_path
        del require_all_packs, baseline_dir, package_version
        blocked_builder_calls.append(edition)
        raise AssertionError("ProMods builder must NEVER run when Core gate blocks")

    def never_called_runner(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        blocked_runner_calls.append([str(a) for a in args])
        raise AssertionError("Runner must NEVER execute when Core gate blocks")

    blocked_res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="all",
        target_edition="summer",
        bundle_dir=blocked_bundle,
        state_path=blocked_core_state,
        promods_state_path=blocked_pm_state,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        promods_builder=never_called_builder,
        runner=never_called_runner,
    )
    assert blocked_res.ok is False
    assert blocked_res.exit_code == 2
    assert blocked_res.gate_report is not None and blocked_res.gate_report.allow is False
    assert blocked_res.editions["summer"].status == "failed"
    assert blocked_res.editions["winter"].status == "skipped_not_targeted"
    assert blocked_res.promods_editions["summer"].status == "failed"
    assert blocked_res.promods_editions["summer"].error_summary is not None
    assert "Core publish anomaly gate" in blocked_res.promods_editions["summer"].error_summary
    assert blocked_res.promods_editions["winter"].status == "skipped_not_targeted"
    assert blocked_builder_calls == []
    assert blocked_runner_calls == []
    assert blocked_core_state.read_bytes() == before_blocked_core
    assert not blocked_pm_state.exists()

    def make_promods_builder(*, fail_winter: bool = False):
        def _builder(
            edition: Season,
            *,
            out_dir: Path,
            mod_dir: Path | None = None,
            snapshot_path: Path | None = None,
            checksums_path: Path | None = None,
            require_all_packs: bool = True,
            baseline_dir: Path | None = None,
            package_version: str | None = None,
        ) -> ProModsBuildOutput:
            del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
            if fail_winter and edition == "winter":
                raise ValueError("Missing ProMods Middle East pack for winter build")
            ver = package_version or "1.62-2026.47"
            ws_dir, file_count = _create_promods_workshop_tree(
                session_core_editions[edition].workshop_dir,
                out_dir / f"workshop_{edition}",
                package_version=ver,
            )
            return ProModsBuildOutput(
                edition=edition,
                package_version=ver,
                packs_discovered=["promods_eu_def", "promods_tgs_defmap"],
                countries_patched=37,
                vanilla_countries_emitted=36,
                promods_countries_emitted=1,
                pm_fuel_modules_emitted=["pm_fuel", "pm_tgs_fuel"],
                workshop_dir=ws_dir,
                workshop_file_count=file_count,
                validation_ok=True,
            )

        return _builder

    # --- 2. Case A1: Core succeeds, ProMods Winter fails -> Core STILL commits & pushes;
    #        ProMods Summer selectively advances local ledger; overall ok=False, exit_code=1.
    case_a_bundle, _ = _stage_fake_bundle(
        tmp_path / "case_a_bundle",
        session_core_editions,
        nested_dist=True,
    )
    _write_valid_v1_bundle_snapshots(case_a_bundle / "dist" / "snapshots")
    repo_a = tmp_path / "repo_a"
    core_state_a = repo_a / "state" / "published.json"
    pm_state_a = repo_a / "state" / "promods_published.local.json"
    prices_a = repo_a / "state" / "prices.lock.json"
    write_published_ledger(PublishedLedger(), core_state_a)
    git_cmds_a: list[list[str]] = []

    def runner_case_a(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if cmd[0] == "git":
            git_cmds_a.append(cmd)
            if cmd[1:4] == ["diff", "--cached", "--quiet"]:
                return subprocess.CompletedProcess(cmd, 1, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        if "workshop-summer.vdf" in script_text:
            item = "3111111111"
        elif "workshop-winter.vdf" in script_text:
            item = "3222222222"
        elif "promods_summer.vdf" in script_text:
            item = "3846827813"
        else:
            raise AssertionError(f"Unexpected upload script: {script_text}")
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    res_a = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="all",
        bundle_dir=case_a_bundle,
        state_path=core_state_a,
        promods_state_path=pm_state_a,
        prices_lock_out_path=prices_a,
        changelogs_out_dir=repo_a,
        repo_root=repo_a,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        promods_builder=make_promods_builder(fail_winter=True),
        runner=runner_case_a,
    )
    assert res_a.ok is False
    assert res_a.exit_code == 1
    assert res_a.editions["summer"].status == "uploaded"
    assert res_a.editions["winter"].status == "uploaded"
    assert res_a.finalization is not None and res_a.finalization.wrote_ledger is True
    assert res_a.prices_lock_updated is True
    assert res_a.git_committed is True
    assert res_a.git_pushed is True
    assert (repo_a / "CHANGELOG_SUMMER.md").is_file()
    assert (repo_a / "CHANGELOG_WINTER.md").is_file()
    assert set(load_published_ledger(core_state_a).editions.keys()) == {"summer", "winter"}

    assert res_a.promods_editions["summer"].status == "uploaded"
    assert res_a.promods_editions["winter"].status == "failed"
    assert res_a.promods_editions["winter"].error_summary is not None
    assert "Middle East" in res_a.promods_editions["winter"].error_summary
    assert res_a.promods_finalization is not None
    assert res_a.promods_finalization.advanced_editions == ["summer"]
    assert res_a.promods_finalization.failed_editions == ["winter"]
    assert set(load_local_promods_ledger(pm_state_a, missing_ok=False).editions.keys()) == {
        "summer"
    }

    # --- 3. Case A2: Core succeeds, ProMods pre-flight fails (bundle lacks SHA256SUMS.txt) ->
    #        Core STILL commits & pushes; ProMods records failed outcomes with zero gh calls.
    case_a2_bundle, _ = _stage_fake_bundle(
        tmp_path / "case_a2_bundle",
        session_core_editions,
        nested_dist=True,
    )
    # _stage_fake_bundle writes stub snapshots without SHA256SUMS.txt -> pre-flight fails closed
    repo_a2 = tmp_path / "repo_a2"
    core_state_a2 = repo_a2 / "state" / "published.json"
    pm_state_a2 = repo_a2 / "state" / "promods_published.local.json"
    write_published_ledger(PublishedLedger(), core_state_a2)

    res_a2 = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="all",
        bundle_dir=case_a2_bundle,
        state_path=core_state_a2,
        promods_state_path=pm_state_a2,
        prices_lock_out_path=repo_a2 / "state" / "prices.lock.json",
        changelogs_out_dir=repo_a2,
        repo_root=repo_a2,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        promods_builder=never_called_builder,
        runner=runner_case_a,
    )
    assert res_a2.ok is False
    assert res_a2.exit_code == 1
    assert res_a2.git_committed is True
    assert res_a2.git_pushed is True
    assert res_a2.promods_editions["summer"].status == "failed"
    assert res_a2.promods_editions["winter"].status == "failed"
    assert not pm_state_a2.exists()

    # --- 4. Case B: Core Winter SteamCMD fails after gate-allow, ProMods succeeds ->
    #        ProMods STILL builds/uploads/writes receipts/advances local ledger; Core does NOT push.
    case_b_bundle, _ = _stage_fake_bundle(
        tmp_path / "case_b_bundle",
        session_core_editions,
        nested_dist=True,
    )
    _write_valid_v1_bundle_snapshots(case_b_bundle / "dist" / "snapshots")
    repo_b = tmp_path / "repo_b"
    core_state_b = repo_b / "state" / "published.json"
    pm_state_b = repo_b / "state" / "promods_published.local.json"
    receipts_b = tmp_path / "receipts_b"
    write_published_ledger(PublishedLedger(), core_state_b)
    git_cmds_b: list[list[str]] = []

    def runner_case_b(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if cmd[0] == "git":
            git_cmds_b.append(cmd)
            if cmd[1:4] == ["diff", "--cached", "--quiet"]:
                return subprocess.CompletedProcess(cmd, 1, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        if "workshop-winter.vdf" in script_text:
            return subprocess.CompletedProcess(cmd, 5, "No cached credentials found\n", "")
        if "workshop-summer.vdf" in script_text:
            item = "3111111111"
        elif "promods_summer.vdf" in script_text:
            item = "3846827813"
        elif "promods_winter.vdf" in script_text:
            item = "3846828948"
        else:
            raise AssertionError(f"Unexpected upload script: {script_text}")
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    res_b = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="all",
        bundle_dir=case_b_bundle,
        state_path=core_state_b,
        promods_state_path=pm_state_b,
        prices_lock_out_path=repo_b / "state" / "prices.lock.json",
        changelogs_out_dir=repo_b,
        receipts_dir=receipts_b,
        repo_root=repo_b,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=True,
        promods_builder=make_promods_builder(fail_winter=False),
        runner=runner_case_b,
    )
    assert res_b.ok is False
    assert res_b.exit_code == 1
    assert res_b.editions["summer"].status == "uploaded"
    assert res_b.editions["winter"].status == "failed"
    assert res_b.git_committed is True
    assert res_b.git_pushed is False
    assert all(cmd[:2] != ["git", "push"] for cmd in git_cmds_b)

    assert res_b.promods_editions["summer"].status == "uploaded"
    assert res_b.promods_editions["winter"].status == "uploaded"
    assert (receipts_b / "promods-summer-receipt.json").is_file()
    assert (receipts_b / "promods-winter-receipt.json").is_file()
    assert set(load_local_promods_ledger(pm_state_b, missing_ok=False).editions.keys()) == {
        "summer",
        "winter",
    }


def test_local_workshop_sync_promods_only_leaves_core_and_git_untouched(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-08): --promods-only treats git_commit/git_push as no-op and preserves Core."""
    from ets2_realism.publish.local_sync import (
        render_local_sync_summary_text,
        run_local_workshop_sync,
    )
    from ets2_realism.publish.promods_sync import ProModsBuildOutput

    repo_root = tmp_path / "repo"
    core_state_path = repo_root / "state" / "published.json"
    pm_state_path = repo_root / "state" / "promods_published.local.json"
    prices_lock_path = repo_root / "state" / "prices.lock.json"
    cl_summer = repo_root / "CHANGELOG_SUMMER.md"
    cl_winter = repo_root / "CHANGELOG_WINTER.md"

    write_published_ledger(PublishedLedger(), core_state_path)
    prices_lock_path.write_bytes(b'{"sentinel": "untouched"}\n')
    cl_summer.write_bytes(b"# Core Summer Untouched\n")
    cl_winter.write_bytes(b"# Core Winter Untouched\n")
    before_core = core_state_path.read_bytes()
    before_prices = prices_lock_path.read_bytes()
    before_cl_s = cl_summer.read_bytes()
    before_cl_w = cl_winter.read_bytes()

    snaps_dir = tmp_path / "explicit_snaps"
    _write_valid_v1_bundle_snapshots(snaps_dir, editions=("summer",))

    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")

    git_invocations: list[list[str]] = []

    def empty_packs_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
        ver = package_version or "1.62-2026.52"
        ws_dir, file_count = _create_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
            package_version=ver,
        )
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=[],
            countries_patched=36,
            vanilla_countries_emitted=36,
            promods_countries_emitted=0,
            pm_fuel_modules_emitted=[],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def runner_no_git(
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
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if cmd[0] == "git":
            git_invocations.append(cmd)
            raise AssertionError("git must NEVER run in sync_scope='promods'")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        return subprocess.CompletedProcess(
            cmd,
            0,
            "Logged in OK\nPublishedFileID 3846827813\nCommitting update...Success.\n",
            "",
        )

    # Target summer only (winter item ID is None) with git_commit=True, git_push=True
    res = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        promods_summer_item_id=3846827813,
        promods_winter_item_id=None,
        sync_scope="promods",
        target_edition="summer",
        bundle_dir=None,
        snapshots_dir=snaps_dir,
        state_path=core_state_path,
        promods_state_path=pm_state_path,
        prices_lock_out_path=prices_lock_path,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        allow_partial_packs=True,
        git_commit=True,
        git_push=True,
        promods_builder=empty_packs_builder,
        runner=runner_no_git,
    )
    assert res.ok is True
    assert res.exit_code == 0
    assert res.bundle_dir is None
    assert res.gate_report is None
    assert res.editions["summer"].status == "skipped_not_targeted"
    assert res.editions["winter"].status == "skipped_not_targeted"
    assert res.promods_editions["summer"].status == "uploaded"
    assert res.promods_editions["winter"].status == "skipped_not_targeted"
    assert res.git_committed is False
    assert res.git_pushed is False
    assert res.prices_lock_updated is False
    assert git_invocations == []
    assert core_state_path.read_bytes() == before_core
    assert prices_lock_path.read_bytes() == before_prices
    assert cl_summer.read_bytes() == before_cl_s
    assert cl_winter.read_bytes() == before_cl_w

    rendered = render_local_sync_summary_text(res)
    assert "Gate verdict: SKIPPED (promods-only)" in rendered
    assert "ProMods Editions:" in rendered
    assert "packs=" not in rendered  # empty packs_discovered omitted cleanly


def test_local_workshop_sync_core_text_omits_promods_section(
    tmp_path: Path,
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """PMSYNC-03 (D-04): sync_scope='core' omits ProMods Editions and ProMods Ledger sections."""
    from ets2_realism.publish.local_sync import (
        render_local_sync_summary_text,
        run_local_workshop_sync,
    )

    bundle_dir, _ = _stage_fake_bundle(
        tmp_path / "core_text_bundle",
        session_core_editions,
        nested_dist=True,
    )
    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    summary = run_local_workshop_sync(
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        sync_scope="core",
        bundle_dir=bundle_dir,
        state_path=state_path,
        baseline_dir=BASELINE_DIR,
        dry_run=True,
    )
    assert summary.ok is True
    assert summary.sync_scope == "core"
    assert summary.promods_editions == {}
    assert summary.promods_finalization is None

    rendered = render_local_sync_summary_text(summary)
    assert "ProMods Editions:" not in rendered
    assert "ProMods Ledger:" not in rendered
    assert "Gate verdict: ALLOW" in rendered
    assert "Scope:" not in rendered


def test_cli_publish_local_sync_promods_scope_matrix_env_and_di_wiring(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """PMSYNC-03 (D-01, D-02, D-06, D-15): CLI scope flags, opt-in env guard, and DI wiring."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish.local_sync import (
        LocalSyncEditionOutcome,
        LocalSyncScope,
        LocalSyncSummary,
    )

    captured_kwargs: dict[str, object] = {}

    def fake_run_local_sync(**kwargs: object) -> LocalSyncSummary:
        captured_kwargs.clear()
        captured_kwargs.update(kwargs)
        scope = cast(LocalSyncScope, kwargs.get("sync_scope", "core"))
        return LocalSyncSummary(
            bundle_dir=None if scope == "promods" else tmp_path / "bundle",
            downloaded_run_id=None,
            sync_scope=scope,
            target_edition="all",
            layout="dir",
            dry_run=bool(kwargs.get("dry_run")),
            force=bool(kwargs.get("force")),
            allow_core_anomalies=bool(kwargs.get("allow_core_anomalies")),
            gate_report=None,
            editions={
                "summer": LocalSyncEditionOutcome(edition="summer", status="skipped_not_targeted"),
                "winter": LocalSyncEditionOutcome(edition="winter", status="skipped_not_targeted"),
            },
            ok=True,
            exit_code=0,
        )

    monkeypatch.setattr(publish_cmd_mod, "run_local_workshop_sync", fake_run_local_sync)

    # 1. Core-only default ignores ambient STEAM_PROMODS_*_ITEM_ID and ETS2_MOD_DIR (D-02)
    monkeypatch.setenv("STEAM_SUMMER_ITEM_ID", "3111111111")
    monkeypatch.setenv("STEAM_WINTER_ITEM_ID", "3222222222")
    monkeypatch.setenv("STEAM_PROMODS_SUMMER_ITEM_ID", "3111111111")
    monkeypatch.setenv("STEAM_PROMODS_WINTER_ITEM_ID", "3222222222")
    monkeypatch.setenv("ETS2_MOD_DIR", str(tmp_path / "ambient_mods"))

    rc_core = main(["publish", "local-sync", "--dry-run"])
    cap_core = capsys.readouterr()
    assert rc_core == 0, cap_core.err
    assert captured_kwargs["sync_scope"] == "core"
    assert captured_kwargs["promods_summer_item_id"] is None
    assert captured_kwargs["promods_winter_item_id"] is None
    assert captured_kwargs["mod_dir"] is None
    assert captured_kwargs["promods_builder"] is None

    expected_builder = (
        publish_cmd_mod._build_promods_for_local_sync  # pyright: ignore[reportPrivateUsage]
    )

    # 2. --include-promods resolves scope="all", reads ProMods env vars, injects DI callback
    monkeypatch.setenv("STEAM_PROMODS_SUMMER_ITEM_ID", "3846827813")
    monkeypatch.setenv("STEAM_PROMODS_WINTER_ITEM_ID", "3846828948")
    rc_all = main(["publish", "local-sync", "--include-promods", "--dry-run"])
    cap_all = capsys.readouterr()
    assert rc_all == 0, cap_all.err
    assert captured_kwargs["sync_scope"] == "all"
    assert captured_kwargs["promods_summer_item_id"] == 3846827813
    assert captured_kwargs["promods_winter_item_id"] == 3846828948
    assert captured_kwargs["mod_dir"] == tmp_path / "ambient_mods"
    assert captured_kwargs["promods_builder"] is expected_builder

    # 3. --promods-only resolves scope="promods" and injects DI callback
    rc_pm = main(["publish", "local-sync", "--promods-only", "--dry-run"])
    cap_pm = capsys.readouterr()
    assert rc_pm == 0, cap_pm.err
    assert captured_kwargs["sync_scope"] == "promods"
    assert captured_kwargs["promods_builder"] is expected_builder

    # 4. Contradictory combinations fail fast with exit code 1 before invoking runner
    for conflict_argv in (
        ["publish", "local-sync", "--include-promods", "--promods-only"],
        ["publish", "local-sync", "--sync-scope", "core", "--include-promods"],
        ["publish", "local-sync", "--sync-scope", "core", "--promods-only"],
        ["publish", "local-sync", "--sync-scope", "all", "--promods-only"],
        ["publish", "local-sync", "--sync-scope", "promods", "--include-promods"],
    ):
        captured_kwargs.clear()
        rc_bad = main(conflict_argv)
        cap_bad = capsys.readouterr()
        assert rc_bad == 1, f"Expected exit 1 for {conflict_argv}, got {rc_bad}"
        assert "cannot be combined" in cap_bad.err
        assert captured_kwargs == {}


def test_cli_build_promods_for_local_sync_di_adapter_mapping_and_validation_guard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PMSYNC-03 (D-06): _build_promods_for_local_sync maps report fields and rejects invalid."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.merge.promods_builder import ProModsBuildReport
    from ets2_realism.publish.promods_sync import ProModsBuildOutput

    adapter = (
        publish_cmd_mod._build_promods_for_local_sync  # pyright: ignore[reportPrivateUsage]
    )
    captured_call: dict[str, object] = {}

    def _fake_build_promods_edition(
        edition: Season,
        out_dir: Path,
        **kwargs: object,
    ) -> ProModsBuildReport:
        captured_call.clear()
        captured_call["edition"] = edition
        captured_call["out_dir"] = out_dir
        captured_call.update(kwargs)
        return ProModsBuildReport(
            edition=edition,
            package_version=str(kwargs.get("package_version") or "1.62-2026.52"),
            packs_discovered=["promods_eu_def", "promods_tgs_defmap", "promods_me_defmap"],
            countries_patched=78,
            vanilla_countries_emitted=36,
            promods_countries_emitted=42,
            pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
            workshop_dir=out_dir / "workshop" / f"promods_{edition}",
            local_zip_path=out_dir / "local" / f"ETS2_Country_Realism_ProMods_{edition}.zip",
            workshop_file_count=512,
            local_zip_sha256="a" * 64,
            validation_ok=True,
        )

    monkeypatch.setattr(publish_cmd_mod, "build_promods_edition", _fake_build_promods_edition)

    out_dir = tmp_path / "pm_out"
    mod_dir = tmp_path / "mods"
    snap_path = tmp_path / "snaps" / "realism-snapshot-summer.json"
    checksums_path = tmp_path / "snaps" / "SHA256SUMS.txt"

    result = adapter(
        "summer",
        out_dir=out_dir,
        mod_dir=mod_dir,
        snapshot_path=snap_path,
        checksums_path=checksums_path,
        require_all_packs=False,
        baseline_dir=BASELINE_DIR,
        package_version="1.62-2026.52.1",
    )

    assert isinstance(result, ProModsBuildOutput)
    assert captured_call == {
        "edition": "summer",
        "out_dir": out_dir,
        "mod_dir": mod_dir,
        "snapshot_path": snap_path,
        "checksums_path": checksums_path,
        "require_all_packs": False,
        "baseline_dir": BASELINE_DIR,
        "package_version": "1.62-2026.52.1",
    }
    assert result.edition == "summer"
    assert result.package_version == "1.62-2026.52.1"
    assert result.packs_discovered == ["promods_eu_def", "promods_tgs_defmap", "promods_me_defmap"]
    assert result.countries_patched == 78
    assert result.vanilla_countries_emitted == 36
    assert result.promods_countries_emitted == 42
    assert result.pm_fuel_modules_emitted == ["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"]
    assert result.workshop_dir == out_dir / "workshop" / "promods_summer"
    assert result.workshop_file_count == 512
    assert result.validation_ok is True

    # validation_ok=False must raise ValueError instead of passing invalid payload downstream
    def _fake_invalid_build(
        edition: Season,
        out_dir: Path,
        **kwargs: object,
    ) -> ProModsBuildReport:
        del kwargs
        return ProModsBuildReport(
            edition=edition,
            package_version="1.62-2026.52",
            packs_discovered=["promods_eu_def"],
            countries_patched=36,
            vanilla_countries_emitted=36,
            promods_countries_emitted=0,
            pm_fuel_modules_emitted=[],
            workshop_dir=out_dir / "workshop" / f"promods_{edition}",
            local_zip_path=out_dir / "local" / f"ETS2_Country_Realism_ProMods_{edition}.zip",
            workshop_file_count=10,
            local_zip_sha256="b" * 64,
            validation_ok=False,
        )

    monkeypatch.setattr(publish_cmd_mod, "build_promods_edition", _fake_invalid_build)
    with pytest.raises(ValueError, match="validation_ok=False"):
        adapter("winter", out_dir=out_dir)


def test_cli_publish_local_sync_matching_combos_env_precedence_and_option_forwarding(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """PMSYNC-03 (D-01, D-02, D-15): matching combos, invalid env handling, and arg forwarding."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish.local_sync import (
        LocalSyncEditionOutcome,
        LocalSyncScope,
        LocalSyncSummary,
    )
    from ets2_realism.publish.promods_sync import DEFAULT_PROMODS_STATE_PATH

    captured_kwargs: dict[str, object] = {}

    def fake_run_local_sync(**kwargs: object) -> LocalSyncSummary:
        captured_kwargs.clear()
        captured_kwargs.update(kwargs)
        scope = cast(LocalSyncScope, kwargs.get("sync_scope", "core"))
        return LocalSyncSummary(
            bundle_dir=None if scope == "promods" else tmp_path / "bundle",
            downloaded_run_id=None,
            sync_scope=scope,
            target_edition="all",
            layout="dir",
            dry_run=bool(kwargs.get("dry_run")),
            force=bool(kwargs.get("force")),
            allow_core_anomalies=bool(kwargs.get("allow_core_anomalies")),
            gate_report=None,
            editions={
                "summer": LocalSyncEditionOutcome(edition="summer", status="skipped_not_targeted"),
                "winter": LocalSyncEditionOutcome(edition="winter", status="skipped_not_targeted"),
            },
            ok=True,
            exit_code=0,
        )

    monkeypatch.setattr(publish_cmd_mod, "run_local_workshop_sync", fake_run_local_sync)
    monkeypatch.delenv("STEAM_SUMMER_ITEM_ID", raising=False)
    monkeypatch.delenv("STEAM_WINTER_ITEM_ID", raising=False)

    # 1. Invalid non-numeric STEAM_PROMODS_SUMMER_ITEM_ID ignored on Core-only runs (D-02)
    monkeypatch.setenv("STEAM_PROMODS_SUMMER_ITEM_ID", "abc")
    monkeypatch.setenv("STEAM_PROMODS_WINTER_ITEM_ID", "0")
    rc_core = main(["publish", "local-sync", "--sync-scope", "core", "--dry-run"])
    cap_core = capsys.readouterr()
    assert rc_core == 0, cap_core.err
    assert captured_kwargs["sync_scope"] == "core"
    assert captured_kwargs["promods_summer_item_id"] is None
    assert captured_kwargs["promods_winter_item_id"] is None
    assert captured_kwargs["promods_state_path"] == DEFAULT_PROMODS_STATE_PATH
    assert captured_kwargs["allow_partial_packs"] is False
    assert captured_kwargs["promods_builder"] is None

    # 2. Same invalid STEAM_PROMODS_SUMMER_ITEM_ID fails fast with exit 1 on --include-promods
    captured_kwargs.clear()
    rc_bad_env = main(["publish", "local-sync", "--include-promods", "--dry-run"])
    cap_bad_env = capsys.readouterr()
    assert rc_bad_env == 1
    assert "STEAM_PROMODS_SUMMER_ITEM_ID" in cap_bad_env.err
    assert captured_kwargs == {}

    # 3. Invalid STEAM_PROMODS_WINTER_ITEM_ID="0" fails fast with exit 1 on --promods-only
    monkeypatch.setenv("STEAM_PROMODS_SUMMER_ITEM_ID", "3846827813")
    captured_kwargs.clear()
    rc_zero_env = main(["publish", "local-sync", "--promods-only", "--dry-run"])
    cap_zero_env = capsys.readouterr()
    assert rc_zero_env == 1
    assert "STEAM_PROMODS_WINTER_ITEM_ID" in cap_zero_env.err
    assert captured_kwargs == {}

    # 4. Matching redundant combos resolve cleanly + ETS2_MOD_DIR fallback vs --mod-dir precedence
    monkeypatch.setenv("STEAM_PROMODS_WINTER_ITEM_ID", "3846828948")
    env_mod_dir = tmp_path / "env_mods"
    cli_mod_dir = tmp_path / "cli_mods"
    snaps_dir = tmp_path / "explicit_snaps"
    pm_state_path = tmp_path / "custom" / "promods_published.local.json"
    monkeypatch.setenv("ETS2_MOD_DIR", str(env_mod_dir))

    rc_match_all = main(
        [
            "publish",
            "local-sync",
            "--sync-scope",
            "all",
            "--include-promods",
            "--dry-run",
        ]
    )
    cap_match_all = capsys.readouterr()
    assert rc_match_all == 0, cap_match_all.err
    assert captured_kwargs["sync_scope"] == "all"
    assert captured_kwargs["mod_dir"] == env_mod_dir
    assert captured_kwargs["promods_summer_item_id"] == 3846827813
    assert captured_kwargs["promods_winter_item_id"] == 3846828948
    assert captured_kwargs["allow_partial_packs"] is False
    assert captured_kwargs["snapshots_dir"] is None

    rc_match_pm = main(
        [
            "publish",
            "local-sync",
            "--sync-scope",
            "promods",
            "--promods-only",
            "--promods-summer-item-id",
            "3999000001",
            "--promods-winter-item-id",
            "3999000002",
            "--mod-dir",
            str(cli_mod_dir),
            "--snapshots-dir",
            str(snaps_dir),
            "--promods-state",
            str(pm_state_path),
            "--allow-partial-packs",
            "--dry-run",
        ]
    )
    cap_match_pm = capsys.readouterr()
    assert rc_match_pm == 0, cap_match_pm.err
    assert captured_kwargs["sync_scope"] == "promods"
    assert captured_kwargs["promods_summer_item_id"] == 3999000001
    assert captured_kwargs["promods_winter_item_id"] == 3999000002
    assert captured_kwargs["mod_dir"] == cli_mod_dir
    assert captured_kwargs["snapshots_dir"] == snaps_dir
    assert captured_kwargs["promods_state_path"] == pm_state_path
    assert captured_kwargs["allow_partial_packs"] is True

    # 5. Contradictory smoke-probe flags fail fast before calling run_local_workshop_sync
    captured_kwargs.clear()
    rc_smoke_conflict = main(
        [
            "publish",
            "local-sync",
            "--include-promods",
            "--no-smoke-probe",
            "--strict-smoke-probe",
        ]
    )
    cap_smoke_conflict = capsys.readouterr()
    assert rc_smoke_conflict == 1
    assert "--no-smoke-probe" in cap_smoke_conflict.err
    assert captured_kwargs == {}


@pytest.mark.parametrize(
    "exc",
    [
        ProtectedPayloadError("encrypted"),
        UnsupportedCompressionError("unsupported"),
        zlib.error("corrupt stream"),
    ],
)
def test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly(
    exc: Exception,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CR-01 CLI catch (D-05): publish local-sync catches VFS/zlib errors cleanly with exit 1."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main

    def _raise_vfs_error(**kwargs: object) -> object:
        del kwargs
        raise exc

    monkeypatch.setattr(publish_cmd_mod, "run_local_workshop_sync", _raise_vfs_error)
    rc = main(
        [
            "publish",
            "local-sync",
            "--include-promods",
            "--dry-run",
            "--summer-item-id",
            "111",
            "--winter-item-id",
            "222",
            "--promods-summer-item-id",
            "333",
            "--promods-winter-item-id",
            "444",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert captured.err.strip() != ""
    assert "publish local-sync failed" in captured.err
    assert str(exc) in captured.err


def test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides(
    tmp_path: Path,
) -> None:
    """WR-04 & WR-05 (D-05): enum lowercase forwarding, JSON contradictions, and :$false flags."""
    import os
    import shutil

    ps1_path = REPO_ROOT / "scripts" / "local_workshop_sync.ps1"
    pwsh_bin = shutil.which("pwsh") or shutil.which("powershell")
    if pwsh_bin is None:
        pytest.skip("pwsh/powershell not installed on host")

    stub_bin = tmp_path / "stub_bin"
    _write_stub_uv_cmd(stub_bin)

    base_env = dict(os.environ)
    for var in (
        "ETS2R_STEAMCMD",
        "STEAM_USERNAME",
        "STEAM_SUMMER_ITEM_ID",
        "STEAM_WINTER_ITEM_ID",
        "STEAM_PROMODS_SUMMER_ITEM_ID",
        "STEAM_PROMODS_WINTER_ITEM_ID",
        "ETS2_MOD_DIR",
    ):
        base_env.pop(var, None)
    base_env["PATH"] = f"{stub_bin}{os.pathsep}{base_env.get('PATH', '')}"

    # Configs for WR-04a, WR-04b, WR-05a (x2), and WR-05b (x2)
    wr04a_cfg = tmp_path / "wr04a_base.json"
    wr04a_cfg.write_text(
        json.dumps(
            {
                "steamcmd": r"C:\steamcmd\steamcmd.exe",
                "steam_username": "local_user",
                "summer_item_id": "111",
                "winter_item_id": "222",
                "promods_summer_item_id": "333",
                "promods_winter_item_id": "444",
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    wr04b_cfg = tmp_path / "wr04b_mixed_json.json"
    wr04b_cfg.write_text(
        json.dumps(
            {
                "steamcmd": r"C:\steamcmd\steamcmd.exe",
                "steam_username": "local_user",
                "summer_item_id": "111",
                "winter_item_id": "222",
                "promods_summer_item_id": "333",
                "promods_winter_item_id": "444",
                "sync_scope": "ProMods",
                "target_edition": "Winter",
                "layout": "Zip",
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    wr05a_scope_cfg = tmp_path / "wr05a_bad_scope.json"
    wr05a_scope_cfg.write_text(
        json.dumps({"sync_scope": "all", "include_promods": False}) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    wr05a_smoke_cfg = tmp_path / "wr05a_bad_smoke.json"
    wr05a_smoke_cfg.write_text(
        json.dumps({"smoke_probe": False, "strict_smoke_probe": True}) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    wr05b_false_cfg = tmp_path / "wr05b_json_true.json"
    wr05b_false_cfg.write_text(
        json.dumps(
            {
                "include_promods": True,
                "allow_partial_packs": True,
                "strict_smoke_probe": True,
                "summer_item_id": "111",
                "winter_item_id": "222",
                "promods_summer_item_id": "333",
                "promods_winter_item_id": "444",
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    wr05b_nosmoke_cfg = tmp_path / "wr05b_smoke_false.json"
    wr05b_nosmoke_cfg.write_text(
        json.dumps(
            {
                "smoke_probe": False,
                "summer_item_id": "111",
                "winter_item_id": "222",
            }
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    harness_out = tmp_path / "wr04_wr05_harness.json"
    harness_ps1 = tmp_path / "wr04_wr05_harness.ps1"
    harness_ps1.write_text(
        "$ErrorActionPreference = 'Stop'\n"
        f"$ps1 = '{ps1_path.as_posix()}'\n"
        f"$tmp = '{tmp_path.as_posix()}'\n"
        "$results = @()\n"
        "function Invoke-Case([string]$Name, [scriptblock]$Invoke) {\n"
        "  $uvFile = Join-Path $tmp ('uv_' + $Name + '.txt')\n"
        "  if (Test-Path -LiteralPath $uvFile) { Remove-Item -LiteralPath $uvFile -Force }\n"
        "  $env:ETS2R_STUB_UV_OUT = $uvFile\n"
        "  $out = (& $Invoke 6>&1 | Out-String)\n"
        "  $rc = [int]$LASTEXITCODE\n"
        "  $uvCalled = Test-Path -LiteralPath $uvFile\n"
        "  $uvLines = if ($uvCalled) { @(Get-Content -LiteralPath $uvFile) } else { @() }\n"
        "  return [PSCustomObject]@{\n"
        "    name = $Name; rc = $rc; uv_called = $uvCalled;\n"
        "    uv_args = $uvLines; output = $out\n"
        "  }\n"
        "}\n"
        f"$wr04aCfg = '{wr04a_cfg.as_posix()}'\n"
        f"$wr04bCfg = '{wr04b_cfg.as_posix()}'\n"
        f"$wr05aScopeCfg = '{wr05a_scope_cfg.as_posix()}'\n"
        f"$wr05aSmokeCfg = '{wr05a_smoke_cfg.as_posix()}'\n"
        f"$wr05bFalseCfg = '{wr05b_false_cfg.as_posix()}'\n"
        f"$wr05bNoSmokeCfg = '{wr05b_nosmoke_cfg.as_posix()}'\n"
        "$results += Invoke-Case 'wr04_cli_upper' {\n"
        "  & $ps1 -ConfigPath $wr04aCfg -SyncScope ALL -TargetEdition SUMMER -Layout ZIP -NoPause\n"
        "}\n"
        "$results += Invoke-Case 'wr04_json_mixed' {\n"
        "  & $ps1 -ConfigPath $wr04bCfg -NoPause\n"
        "}\n"
        "$results += Invoke-Case 'wr05_contra_scope' {\n"
        "  & $ps1 -ConfigPath $wr05aScopeCfg -ProModsOnly -NoPause\n"
        "}\n"
        "$results += Invoke-Case 'wr05_contra_smoke' {\n"
        "  & $ps1 -ConfigPath $wr05aSmokeCfg -NoSmokeProbe -NoPause\n"
        "}\n"
        "$results += Invoke-Case 'wr05_false_overrides' {\n"
        "  & $ps1 -ConfigPath $wr05bFalseCfg -IncludeProMods:$false "
        "-AllowPartialPacks:$false -StrictSmokeProbe:$false -NoPause\n"
        "}\n"
        "$results += Invoke-Case 'wr05_nosmoke_false' {\n"
        "  & $ps1 -ConfigPath $wr05bNoSmokeCfg -NoSmokeProbe:$false -NoPause\n"
        "}\n"
        "$jsonOut = $results | ConvertTo-Json -Depth 5\n"
        f"Set-Content -LiteralPath '{harness_out.as_posix()}' -Value $jsonOut -Encoding UTF8\n",
        encoding="utf-8",
        newline="\n",
    )

    proc = _run_pwsh_redirected(
        pwsh_bin,
        ["-ExecutionPolicy", "Bypass", "-File", str(harness_ps1)],
        tmp_dir=tmp_path,
        label="wr04_wr05_harness",
        timeout=45.0,
        env=base_env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    cases = {entry["name"]: entry for entry in json.loads(harness_out.read_text("utf-8-sig"))}

    # WR-04a: CLI uppercase enums normalized strictly lowercase
    cli_upper = cases["wr04_cli_upper"]
    assert cli_upper["rc"] == 0, cli_upper["output"]
    assert cli_upper["uv_called"] is True
    cli_upper_args = [str(item) for item in cli_upper["uv_args"]]
    assert cli_upper_args[cli_upper_args.index("--sync-scope") + 1] == "all"
    assert cli_upper_args[cli_upper_args.index("--target-edition") + 1] == "summer"
    assert cli_upper_args[cli_upper_args.index("--layout") + 1] == "zip"

    # WR-04b: JSON mixed-case enums normalized strictly lowercase
    json_mixed = cases["wr04_json_mixed"]
    assert json_mixed["rc"] == 0, json_mixed["output"]
    assert json_mixed["uv_called"] is True
    json_mixed_args = [str(item) for item in json_mixed["uv_args"]]
    assert json_mixed_args[json_mixed_args.index("--sync-scope") + 1] == "promods"
    assert json_mixed_args[json_mixed_args.index("--target-edition") + 1] == "winter"
    assert json_mixed_args[json_mixed_args.index("--layout") + 1] == "zip"

    # WR-05a: upfront JSON contradictions fail fast with rc=1 and zero uv invocation
    for contra_name in ("wr05_contra_scope", "wr05_contra_smoke"):
        contra = cases[contra_name]
        assert contra["rc"] == 1, f"{contra_name} expected rc=1, got {contra}"
        assert contra["uv_called"] is False, f"{contra_name} must not invoke uv"

    # WR-05b (1): explicit -$Switch:$false overrides beat JSON true values
    false_ov = cases["wr05_false_overrides"]
    assert false_ov["rc"] == 0, false_ov["output"]
    assert false_ov["uv_called"] is True
    false_ov_args = [str(item) for item in false_ov["uv_args"]]
    assert "--summer-item-id" in false_ov_args
    assert "--winter-item-id" in false_ov_args
    for excluded_flag in (
        "--sync-scope",
        "--include-promods",
        "--promods-only",
        "--promods-summer-item-id",
        "--promods-winter-item-id",
        "--allow-partial-packs",
        "--strict-smoke-probe",
    ):
        assert excluded_flag not in false_ov_args, (
            f"Explicit :$false override must suppress {excluded_flag}: {false_ov_args}"
        )

    # WR-05b (2): explicit -NoSmokeProbe:$false beats JSON {"smoke_probe": false}
    nosmoke_false = cases["wr05_nosmoke_false"]
    assert nosmoke_false["rc"] == 0, nosmoke_false["output"]
    assert nosmoke_false["uv_called"] is True
    nosmoke_false_args = [str(item) for item in nosmoke_false["uv_args"]]
    assert "--no-smoke-probe" not in nosmoke_false_args


def test_local_sync_gh_download_git_sync_and_arg_validation_edge_branches(
    tmp_path: Path,
) -> None:
    """Cover gh bundle download, opt-in git sync, allowlist filter, and upfront arg guards."""
    from ets2_realism.publish import local_sync as local_sync_mod

    def _make_runner(
        responses: list[subprocess.CompletedProcess[str]],
    ) -> local_sync_mod.SubprocessRunnerWithCwd:
        queue = list(responses)

        def _runner(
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
            del capture_output, text, encoding, errors, timeout, env, cwd, check
            assert queue, f"Unexpected subprocess call: {args}"
            return queue.pop(0)

        return _runner

    download_fn = local_sync_mod._download_latest_phase_a_bundle  # pyright: ignore[reportPrivateUsage]
    dl_dir = tmp_path / "dl"
    for stdout_text, expected_err in (
        ("{not json", "Invalid JSON"),
        ("[]", "No successful"),
        ("[123]", "Unexpected non-object entry"),
        ('[{"databaseId": true}]', "Missing or invalid databaseId"),
        ('[{"databaseId": 0}]', "Missing or invalid databaseId"),
    ):
        with pytest.raises(ValueError, match=expected_err):
            download_fn(
                download_dir=dl_dir,
                workflow_name="phase-a-release.yml",
                branch="main",
                artifact_name="phase-a-release-bundle",
                gh_executable="gh",
                runner=_make_runner([subprocess.CompletedProcess(["gh"], 0, stdout_text, "")]),
            )

    with pytest.raises(ValueError, match="Failed to download artifact"):
        download_fn(
            download_dir=dl_dir,
            workflow_name="phase-a-release.yml",
            branch="main",
            artifact_name="phase-a-release-bundle",
            gh_executable="gh",
            runner=_make_runner(
                [
                    subprocess.CompletedProcess(["gh"], 0, '[{"databaseId": 42}]', ""),
                    subprocess.CompletedProcess(["gh"], 1, "", "artifact expired"),
                ]
            ),
        )

    # _select_allowlisted_updated_git_paths filters missing, outside-repo, and non-allowlisted
    repo = tmp_path / "repo"
    (repo / "state").mkdir(parents=True)
    published = repo / "state" / "published.json"
    published.write_text("{}", encoding="utf-8")
    rogue = repo / "state" / "promods_published.local.json"
    rogue.write_text("{}", encoding="utf-8")
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    select_fn = local_sync_mod._select_allowlisted_updated_git_paths  # pyright: ignore[reportPrivateUsage]
    assert select_fn(repo, [repo / "missing.json", outside, rogue, published]) == [
        "state/published.json"
    ]

    # _run_opt_in_git_sync error & no-op branches
    git_sync_fn = local_sync_mod._run_opt_in_git_sync  # pyright: ignore[reportPrivateUsage]
    assert git_sync_fn(
        repo_root=repo,
        build_date="2026-12-29",
        updated_paths=[rogue],
        git_executable="git",
        git_push=False,
        runner=_make_runner([]),
    ) == (False, False)

    with pytest.raises(ValueError, match="git add failed"):
        git_sync_fn(
            repo_root=repo,
            build_date="2026-12-29",
            updated_paths=[published],
            git_executable="git",
            git_push=False,
            runner=_make_runner([subprocess.CompletedProcess(["git"], 1, "", "index locked")]),
        )

    assert git_sync_fn(
        repo_root=repo,
        build_date="2026-12-29",
        updated_paths=[published],
        git_executable="git",
        git_push=False,
        runner=_make_runner(
            [
                subprocess.CompletedProcess(["git"], 0, "", ""),
                subprocess.CompletedProcess(["git"], 0, "", ""),
            ]
        ),
    ) == (False, False)

    with pytest.raises(ValueError, match="git diff --cached --quiet failed"):
        git_sync_fn(
            repo_root=repo,
            build_date="2026-12-29",
            updated_paths=[published],
            git_executable="git",
            git_push=False,
            runner=_make_runner(
                [
                    subprocess.CompletedProcess(["git"], 0, "", ""),
                    subprocess.CompletedProcess(["git"], 2, "", "corrupt repo"),
                ]
            ),
        )

    with pytest.raises(ValueError, match="git commit failed"):
        git_sync_fn(
            repo_root=repo,
            build_date="2026-12-29",
            updated_paths=[published],
            git_executable="git",
            git_push=False,
            runner=_make_runner(
                [
                    subprocess.CompletedProcess(["git"], 0, "", ""),
                    subprocess.CompletedProcess(["git"], 1, "", ""),
                    subprocess.CompletedProcess(["git"], 1, "", "hook rejected"),
                ]
            ),
        )

    with pytest.raises(ValueError, match="git push failed"):
        git_sync_fn(
            repo_root=repo,
            build_date="2026-12-29",
            updated_paths=[published],
            git_executable="git",
            git_push=True,
            runner=_make_runner(
                [
                    subprocess.CompletedProcess(["git"], 0, "", ""),
                    subprocess.CompletedProcess(["git"], 1, "", ""),
                    subprocess.CompletedProcess(["git"], 0, "", ""),
                    subprocess.CompletedProcess(["git"], 1, "", "non-fast-forward"),
                ]
            ),
        )

    # Upfront run_local_workshop_sync argument validation guards
    with pytest.raises(ValueError, match="Unsupported sync_scope"):
        local_sync_mod.run_local_workshop_sync(sync_scope="invalid")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="git_push=True requires git_commit=True"):
        local_sync_mod.run_local_workshop_sync(git_push=True, git_commit=False)
    with pytest.raises(ValueError, match="strict_smoke_probe=True requires smoke_probe=True"):
        local_sync_mod.run_local_workshop_sync(strict_smoke_probe=True, smoke_probe=False)
    with pytest.raises(ValueError, match="Unsupported target_edition"):
        local_sync_mod.run_local_workshop_sync(target_edition="spring")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Unsupported layout"):
        local_sync_mod.run_local_workshop_sync(layout="tar")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Invalid Git branch filter"):
        local_sync_mod.run_local_workshop_sync(branch="--flag")
