"""Offline unit, CLI, AST purity, and Windows launcher tests for publish local-sync."""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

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
    assert recorded_gh_cmds[0][:7] == [
        "gh",
        "run",
        "list",
        "--workflow",
        DEFAULT_PHASE_A_WORKFLOW,
        "--status",
        "success",
    ]
    assert DEFAULT_PHASE_A_ARTIFACT_NAME in recorded_gh_cmds[1]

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
    assert "state/published.json" in staged_files
    assert "state/prices.lock.json" in staged_files
    assert "CHANGELOG_SUMMER.md" in staged_files

    assert git_cmds[1] == ["git", "diff", "--cached", "--quiet"]
    assert git_cmds[2][:2] == ["git", "commit"]
    assert git_cmds[3] == ["git", "push"]
    for cmd in git_cmds:
        assert "--force" not in cmd
        assert "-f" not in cmd

    # Clean staged diff (rc == 0) skips commit & push cleanly
    git_cmds.clear()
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
    assert res_clean.git_committed is False
    assert res_clean.git_pushed is False
    assert len(git_cmds) == 2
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
