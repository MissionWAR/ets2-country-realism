"""Unit and CLI tests for quarantined workflow summary helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ets2_realism.cli import main


def _sample_fetch_summary_payload() -> dict[str, object]:
    return {
        "eu_tier1_feeds_succeeded": 9,
        "eu_tier1_feeds_failed": 1,
        "global_tier1_feeds_succeeded": 5,
        "global_tier1_feeds_failed": 0,
        "tier2_feeds_succeeded": 5,
        "tier2_feeds_failed": 0,
        "countries_updated": 180,
        "countries_fallback": 45,
        "alerts": [
            {
                "severity": "warning",
                "code": "feed_timeout",
                "scope": "DE",
                "detail": "Upstream HTTP 503 retained previous lock value",
            },
            {
                "severity": "warning",
                "code": "stale_tier3_curated",
                "scope": "AF",
                "detail": "Overdue >180d",
            },
        ],
    }


def _sample_release_summary_payload(
    *,
    any_changed: bool = True,
    snapshots_changed: bool = True,
    summer_changed: bool = True,
    winter_changed: bool = False,
    changed_editions: list[str] | None = None,
    force_run: bool = False,
) -> dict[str, object]:
    editions_list = ["summer"] if changed_editions is None else changed_editions
    sha_a = "a" * 64
    sha_b = "b" * 64
    sha_c = "c" * 64
    sha_d = "d" * 64
    return {
        "build_date": "2026-12-04",
        "force_run": force_run,
        "any_changed": any_changed,
        "snapshots_changed": snapshots_changed,
        "summer_changed": summer_changed,
        "winter_changed": winter_changed,
        "changed_editions": editions_list,
        "editions": {
            "summer": {
                "edition": "summer",
                "changed": summer_changed,
                "snapshot_changed": snapshots_changed,
                "package_version": "1.62-2026.49",
                "previous_package_version": "1.62-2026.48",
                "payload_sha256": sha_a,
                "snapshot_sha256": sha_b,
                "workshop_dir": "dist/workshop/summer",
                "local_zip_path": "dist/local/ETS2_Country_Realism_Core_Summer.zip",
                "snapshot_path": "dist/snapshots/realism-snapshot-summer.json",
                "changelog_path": "CHANGELOG_SUMMER.md",
                "validation_ok": True,
            },
            "winter": {
                "edition": "winter",
                "changed": winter_changed,
                "snapshot_changed": False,
                "package_version": "1.62-2026.48",
                "previous_package_version": "1.62-2026.48",
                "payload_sha256": sha_c,
                "snapshot_sha256": sha_d,
                "workshop_dir": "dist/workshop/winter",
                "local_zip_path": "dist/local/ETS2_Country_Realism_Core_Winter.zip",
                "snapshot_path": "dist/snapshots/realism-snapshot-winter.json",
                "changelog_path": None,
                "validation_ok": True,
            },
        },
    }


def test_cli_publish_format_summary_step_summary_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps(_sample_fetch_summary_payload()), encoding="utf-8")

    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "step-summary",
            "--fetch-summary",
            str(fetch_path),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.err == ""
    assert captured.out.endswith("\n")
    assert "\r" not in captured.out
    assert captured.out == (
        "### Phase A Fetch Summary\n"
        "\n"
        "- **EU Core Tier 1 Feeds Succeeded / Failed:** `9` / `1`\n"
        "- **Global Tier 1 Feeds Succeeded / Failed:** `5` / `0`\n"
        "- **Tier 2 National Portals Succeeded / Failed:** `5` / `0`\n"
        "- **Countries Updated / Fallback:** `180` / `45`\n"
        "- **Alerts:** `2`\n"
        "\n"
        "#### Circuit-Breaker & Staleness Alerts\n"
        "- **[WARNING] `feed_timeout` (`DE`):** Upstream HTTP 503 retained previous lock value\n"
        "- **[WARNING] `stale_tier3_curated` (`tier3`):** `1` "
        "Tier 3 curated baseline territories overdue (>180d).\n"
    )


def test_cli_publish_format_summary_pr_body_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps(_sample_fetch_summary_payload()), encoding="utf-8")

    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "pr-body",
            "--fetch-summary",
            str(fetch_path),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.err == ""
    assert captured.out.endswith("\n")
    assert "\r" not in captured.out
    assert (
        "### Maintainer Handoff Checklist (Manual SCS Workshop Uploader — AppID 421800)\n"
        in captured.out
    )
    assert "\n### Circuit-Breaker & Staleness Alerts\n" in captured.out
    assert (
        "- **[WARNING] `feed_timeout` (`DE`):** Upstream HTTP 503 retained previous lock value\n"
        in captured.out
    )
    assert (
        "- **[WARNING] `stale_tier3_curated` (`tier3`):** `1` "
        "Tier 3 curated baseline territories overdue (>180d).\n" in captured.out
    )


def test_cli_publish_format_summary_github_output_append_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    release_path = tmp_path / "release_summary.json"
    release_path.write_text(json.dumps(_sample_release_summary_payload()), encoding="utf-8")

    out_file = tmp_path / "github_output.txt"
    out_file.write_bytes(b"existing_key=existing_val\n")
    before_inode = out_file.stat().st_ino

    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "github-output",
            "--release-summary",
            str(release_path),
            "--out",
            str(out_file),
            "--append",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""
    assert out_file.stat().st_ino == before_inode
    raw = out_file.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.decode("utf-8") == (
        "existing_key=existing_val\n"
        "any_changed=true\n"
        "snapshots_changed=true\n"
        "summer_changed=true\n"
        "winter_changed=false\n"
        "changed_editions=summer\n"
        "force_run=false\n"
    )
