"""Unit and CLI tests for quarantined workflow summary helpers."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import cast

import pytest

import ets2_realism.audit as audit_pkg
import ets2_realism.publish as publish_pkg
from ets2_realism.audit import (
    OsmSpeedAuditReport,
    SpeedDriftFinding,
    render_osm_audit_github_outputs,
    render_osm_audit_issue_body,
    render_osm_audit_step_summary_markdown,
)
from ets2_realism.audit.workflow_summary import (
    _format_github_output_line as _audit_format_github_output_line,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.cli import main
from ets2_realism.cli._common import _emit_text_output
from ets2_realism.normalize.currencies import EXTENDED_GLOBAL_CURRENCIES
from ets2_realism.publish import (
    AnomalyGateReport,
    EditionReleaseResult,
    GateFinding,
    LedgerFinalizationResult,
    PhaseAReleaseSummary,
    PublishedEditionState,
    PublishedLedger,
    SmokeProbeResult,
    SteamCmdPublishReceipt,
    render_fetch_step_summary_markdown,
    render_publish_receipt_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
)
from ets2_realism.publish import workflow_summary as publish_ws
from ets2_realism.publish.workflow_summary import (
    _format_github_output_line,  # pyright: ignore[reportPrivateUsage]
    load_fetch_summary_json,
)
from ets2_realism.registry.models import Season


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


def _sample_release_summary_model(
    *,
    any_changed: bool = True,
    snapshots_changed: bool = True,
    summer_changed: bool = True,
    winter_changed: bool = False,
    changed_editions: list[Season] | None = None,
    force_run: bool = False,
) -> PhaseAReleaseSummary:
    editions_list: list[Season] = ["summer"] if changed_editions is None else changed_editions
    return PhaseAReleaseSummary(
        build_date="2026-12-04",
        force_run=force_run,
        any_changed=any_changed,
        snapshots_changed=snapshots_changed,
        summer_changed=summer_changed,
        winter_changed=winter_changed,
        changed_editions=editions_list,
        editions={
            "summer": EditionReleaseResult(
                edition="summer",
                changed=summer_changed,
                snapshot_changed=snapshots_changed,
                package_version="1.62-2026.49",
                previous_package_version="1.62-2026.48",
                payload_sha256="a" * 64,
                snapshot_sha256="b" * 64,
                workshop_dir=Path("dist/workshop/summer"),
                local_zip_path=Path("dist/local/ETS2_Country_Realism_Core_Summer.zip"),
                snapshot_path=Path("dist/snapshots/realism-snapshot-summer.json"),
                changelog_path=Path("CHANGELOG_SUMMER.md"),
                validation_ok=True,
            ),
            "winter": EditionReleaseResult(
                edition="winter",
                changed=winter_changed,
                snapshot_changed=False,
                package_version="1.62-2026.48",
                previous_package_version="1.62-2026.48",
                payload_sha256="c" * 64,
                snapshot_sha256="d" * 64,
                workshop_dir=Path("dist/workshop/winter"),
                local_zip_path=Path("dist/local/ETS2_Country_Realism_Core_Winter.zip"),
                snapshot_path=Path("dist/snapshots/realism-snapshot-winter.json"),
                changelog_path=None,
                validation_ok=True,
            ),
        },
    )


def test_publish_barrel_exports_workflow_summary_renderers() -> None:
    expected = {
        "DEFAULT_ALERT_ISSUE_MAX_CHARS",
        "render_fetch_step_summary_markdown",
        "render_publish_alert_issue_markdown",
        "render_publish_receipt_step_summary_markdown",
        "render_release_github_outputs",
        "render_release_pr_body_markdown",
        "run_local_workshop_sync",
    }
    assert expected <= set(publish_pkg.__all__)
    assert len(publish_pkg.__all__) == len(set(publish_pkg.__all__))
    assert publish_pkg.__all__ == sorted(
        publish_pkg.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )


def test_render_fetch_step_summary_legacy_fallback_keys_and_empty_alerts() -> None:
    payload: dict[str, object] = {
        "tier1_feeds_succeeded": 7,
        "tier1_feeds_failed": 2,
        "countries_updated": 30,
        "countries_fallback": 6,
        "alerts": [],
        "extra_unknown_field": {"ignored": True},
    }
    rendered = render_fetch_step_summary_markdown(payload)
    assert rendered == (
        "### Phase A Fetch Summary\n"
        "\n"
        "- **EU Core Tier 1 Feeds Succeeded / Failed:** `7` / `2`\n"
        "- **Global Tier 1 Feeds Succeeded / Failed:** `0` / `0`\n"
        "- **Tier 2 National Portals Succeeded / Failed:** `0` / `0`\n"
        "- **Countries Updated / Fallback:** `30` / `6`\n"
        "- **Alerts:** `0`\n"
    )
    assert "Circuit-Breaker & Staleness Alerts" not in rendered


def test_render_fetch_step_summary_rejects_invalid_counter_and_alerts_types() -> None:
    with pytest.raises(ValueError, match="Expected integer"):
        render_fetch_step_summary_markdown({"eu_tier1_feeds_succeeded": True})

    with pytest.raises(ValueError, match="Expected integer"):
        render_fetch_step_summary_markdown({"countries_updated": "10"})

    with pytest.raises(ValueError, match="Expected list for 'alerts'"):
        render_fetch_step_summary_markdown({"alerts": "not-a-list"})

    with pytest.raises(ValueError, match=r"Expected mapping for alerts\[0\]"):
        render_fetch_step_summary_markdown({"alerts": ["bad-item"]})


def test_render_fetch_step_summary_extended_fx_rollup_boundary_5_vs_6_and_stale_tier3() -> None:
    ext_ccys = sorted(EXTENDED_GLOBAL_CURRENCIES)
    assert len(ext_ccys) >= 6

    five_alerts: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "fx_missing_rate" if i % 2 == 0 else "fx_fallback_retained",
            "scope": ext_ccys[i],
            "detail": f"Extended FX warning {i}",
        }
        for i in range(5)
    ]
    rendered_5 = render_fetch_step_summary_markdown({"alerts": five_alerts})
    assert "#### Circuit-Breaker & Staleness Alerts\n" in rendered_5
    assert "extended_fx_alerts" not in rendered_5
    for i in range(5):
        assert f"(`{ext_ccys[i]}`):*".rstrip("*") in rendered_5
        assert f"Extended FX warning {i}" in rendered_5

    six_alerts: list[dict[str, object]] = [
        *five_alerts,
        {
            "severity": "warning",
            "code": "fx_fallback_retained",
            "scope": ext_ccys[5],
            "detail": "Extended FX warning 5",
        },
        {
            "severity": "error",
            "code": "fx_provider_down",
            "scope": ext_ccys[0],
            "detail": "Error severity stays itemized",
        },
        {
            "severity": "warning",
            "code": "stale_tier3_curated",
            "scope": "AF",
            "detail": "Overdue 1",
        },
        {
            "severity": "warning",
            "code": "stale_tier3_curated",
            "scope": "LY",
            "detail": "Overdue 2",
        },
    ]
    rendered_6 = render_fetch_step_summary_markdown({"alerts": six_alerts})
    assert (
        "- **[WARNING] `extended_fx_alerts` (`extended_fx`):** "
        "`6` extended global FX warning alerts "
        "(`fx_fallback_retained`=3, `fx_missing_rate`=3).\n" in rendered_6
    )
    assert (
        "- **[ERROR] `fx_provider_down` (`"
        f"{ext_ccys[0]}`):** Error severity stays itemized\n" in rendered_6
    )
    assert (
        "- **[WARNING] `stale_tier3_curated` (`tier3`):** `2` "
        "Tier 3 curated baseline territories overdue (>180d).\n" in rendered_6
    )
    assert "Extended FX warning 0" not in rendered_6


def test_render_markdown_neutralizes_injection_payloads_and_caps_lengths() -> None:
    payload: dict[str, object] = {
        "alerts": [
            {
                "severity": "warn<script>alert(1)</script>`|[]\nnext",
                "code": "bad`code|<img src=x>[link](https://evil.example)",
                "scope": "![px](https://evil.example/a.png)",
                "detail": (
                    "<script>alert(1)</script> ![px](https://evil.example/a.png) "
                    "[click](https://evil.example) a|b `code`\r\nsecond line " + ("x" * 300)
                ),
            }
        ]
    }
    rendered = render_fetch_step_summary_markdown(payload)
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "![px](" not in rendered
    assert "!\\[px\\](" in rendered
    assert "[click](" not in rendered
    assert "\\[click\\](" in rendered
    assert "a\\|b" in rendered
    assert "'code'" in rendered
    assert "\r" not in rendered
    alert_lines = [line for line in rendered.splitlines() if line.startswith("- **[")]
    assert len(alert_lines) == 1
    assert "second line" in alert_lines[0]
    assert len(alert_lines[0]) < 420


def test_render_release_pr_body_none_empty_and_populated_alerts() -> None:
    none_body = render_release_pr_body_markdown(None)
    assert none_body.endswith("\n")
    assert "### Maintainer Handoff Checklist (Manual SCS Workshop Uploader — AppID 421800)" in (
        none_body
    )
    assert "Circuit-Breaker & Staleness Alerts" not in none_body

    empty_body = render_release_pr_body_markdown({"alerts": []})
    assert empty_body == none_body

    populated_body = render_release_pr_body_markdown(
        {
            "alerts": [
                {
                    "severity": "warning",
                    "code": "feed_timeout",
                    "scope": "NO",
                    "detail": "<script>x</script>",
                }
            ]
        }
    )
    assert "\n### Circuit-Breaker & Staleness Alerts\n" in populated_body
    assert "#### Circuit-Breaker & Staleness Alerts" not in populated_body
    assert "- **[WARNING] `feed_timeout` (`NO`):** &lt;script&gt;x&lt;/script&gt;\n" in (
        populated_body
    )


def test_render_release_github_outputs_order_empty_editions_and_guards() -> None:
    both_changed = _sample_release_summary_model(
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=True,
        changed_editions=["summer", "winter"],
        force_run=True,
    )
    assert render_release_github_outputs(both_changed) == (
        "any_changed=true\n"
        "snapshots_changed=true\n"
        "summer_changed=true\n"
        "winter_changed=true\n"
        "changed_editions=summer,winter\n"
        "force_run=true\n"
    )

    none_changed = _sample_release_summary_model(
        any_changed=False,
        snapshots_changed=False,
        summer_changed=False,
        winter_changed=False,
        changed_editions=[],
        force_run=False,
    )
    assert render_release_github_outputs(none_changed) == (
        "any_changed=false\n"
        "snapshots_changed=false\n"
        "summer_changed=false\n"
        "winter_changed=false\n"
        "changed_editions=\n"
        "force_run=false\n"
    )

    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _format_github_output_line("", "val")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _format_github_output_line("bad=key", "val")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _format_github_output_line("bad\nkey", "val")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _format_github_output_line("bad\rkey", "val")
    with pytest.raises(ValueError, match="must be single-line"):
        _format_github_output_line("any_changed", "true\ninjected=1")
    with pytest.raises(ValueError, match="must be single-line"):
        _format_github_output_line("any_changed", "true\rinjected=1")

    forged_lf = PhaseAReleaseSummary.model_construct(
        build_date="2026-12-04",
        force_run=False,
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=False,
        changed_editions=cast(list[Season], ["summer\nevil=true"]),
        editions={},
    )
    with pytest.raises(ValueError, match="must be single-line"):
        render_release_github_outputs(forged_lf)

    forged_cr = PhaseAReleaseSummary.model_construct(
        build_date="2026-12-04",
        force_run=False,
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=False,
        changed_editions=cast(list[Season], ["summer\revil=true"]),
        editions={},
    )
    with pytest.raises(ValueError, match="must be single-line"):
        render_release_github_outputs(forged_cr)


@pytest.mark.parametrize("raw_content", ["[]", '"string"', "123", "null", "{bad"])
def test_load_fetch_summary_json_rejects_non_object_and_corrupt_json(
    tmp_path: Path,
    raw_content: str,
) -> None:
    bad_file = tmp_path / "fetch_summary.json"
    bad_file.write_text(raw_content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_fetch_summary_json(bad_file)


def test_load_fetch_summary_json_rejects_utf8_bom_and_missing_file(tmp_path: Path) -> None:
    bom_file = tmp_path / "fetch_summary_bom.json"
    bom_file.write_bytes(b"\xef\xbb\xbf" + json.dumps({"ok": True}).encode("utf-8"))
    with pytest.raises(ValueError, match="Fetch summary must not contain a UTF-8 BOM"):
        load_fetch_summary_json(bom_file)

    with pytest.raises(FileNotFoundError, match="Fetch summary does not exist"):
        load_fetch_summary_json(tmp_path / "missing_fetch_summary.json")


def test_emit_text_output_normalizes_crlf_and_cr_to_lf(tmp_path: Path) -> None:
    out_file = tmp_path / "nested" / "out.txt"
    _emit_text_output("line1\r\nline2\rline3", out_path=out_file, append=False)
    raw = out_file.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw == b"line1\nline2\nline3\n"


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


def test_cli_publish_format_summary_pr_body_missing_fetch_summary_degrades_gracefully(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "pr-body",
            "--fetch-summary",
            str(tmp_path / "does_not_exist.json"),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.err == ""
    assert "### Maintainer Handoff Checklist (Manual SCS Workshop Uploader — AppID 421800)" in (
        captured.out
    )
    assert "Circuit-Breaker & Staleness Alerts" not in captured.out


def test_cli_publish_format_summary_pr_body_directory_fetch_summary_fails_fast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dir_path = tmp_path / "fetch_summary_dir"
    dir_path.mkdir()
    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "pr-body",
            "--fetch-summary",
            str(dir_path),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert "error:" in captured.err


def test_cli_publish_format_summary_missing_required_inputs_fail_fast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rc_step = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "step-summary",
            "--fetch-summary",
            str(tmp_path / "missing_fetch.json"),
        ]
    )
    cap_step = capsys.readouterr()
    assert rc_step == 1
    assert "error:" in cap_step.err

    rc_gh = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "github-output",
            "--release-summary",
            str(tmp_path / "missing_release.json"),
        ]
    )
    cap_gh = capsys.readouterr()
    assert rc_gh == 1
    assert "error:" in cap_gh.err


@pytest.mark.parametrize("raw_content", ["[]", "{bad"])
def test_cli_publish_format_summary_corrupt_or_non_object_json_fails_fast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    raw_content: str,
) -> None:
    bad_path = tmp_path / "bad.json"
    bad_path.write_text(raw_content, encoding="utf-8")

    for mode, flag in (
        ("step-summary", "--fetch-summary"),
        ("pr-body", "--fetch-summary"),
        ("github-output", "--release-summary"),
    ):
        rc = main(
            [
                "publish",
                "format-summary",
                "--mode",
                mode,
                flag,
                str(bad_path),
            ]
        )
        captured = capsys.readouterr()
        assert rc == 1
        assert "error:" in captured.err


def test_cli_publish_format_summary_out_atomic_overwrite_and_append_without_out_rejection(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps({"alerts": []}), encoding="utf-8")

    out_file = tmp_path / "summary.md"
    out_file.write_bytes(b"stale content\r\n")

    rc_write = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "step-summary",
            "--fetch-summary",
            str(fetch_path),
            "--out",
            str(out_file),
        ]
    )
    cap_write = capsys.readouterr()
    assert rc_write == 0
    assert cap_write.out == ""
    assert cap_write.err == ""
    raw = out_file.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")
    assert b"stale content" not in raw
    assert raw.decode("utf-8").startswith("### Phase A Fetch Summary\n")

    rc_bad_append = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "step-summary",
            "--fetch-summary",
            str(fetch_path),
            "--append",
        ]
    )
    cap_bad_append = capsys.readouterr()
    assert rc_bad_append == 1
    assert cap_bad_append.err.strip() == "error: --append requires --out"


def _sample_osm_audit_report_payload() -> dict[str, object]:
    return {
        "schema_version": 1,
        "generated_at": "2026-12-07T00:00:00Z",
        "rules_source": (
            "https://westnordost.github.io/osm-legal-default-speeds/legal_default_speeds.json"
        ),
        "allowlist_path": "data/laws/speed_audit_allowlist.json",
        "countries_checked": 50,
        "countries_matched_in_osm": 48,
        "countries_missing_in_osm": ["IS", "MD"],
        "unacknowledged_drift_count": 2,
        "acknowledged_difference_count": 1,
        "unacknowledged_drifts": [
            {
                "iso2": "DE",
                "country_name": "Germany",
                "vehicle_class": "truck",
                "lane_speed_class": "motorway",
                "field": "limit",
                "speed_unit": "kmh",
                "law_value": 80,
                "osm_value": 90,
                "osm_raw": "90",
                "acknowledged": False,
                "statutory_rationale": None,
                "verified_date": None,
            },
            {
                "iso2": "FR",
                "country_name": "France",
                "vehicle_class": "car",
                "lane_speed_class": "local_road",
                "field": "urban_limit",
                "speed_unit": "kmh",
                "law_value": 50,
                "osm_value": 30,
                "osm_raw": "30",
                "acknowledged": False,
                "statutory_rationale": None,
                "verified_date": None,
            },
        ],
        "acknowledged_differences": [
            {
                "iso2": "AT",
                "country_name": "Austria",
                "vehicle_class": "truck",
                "lane_speed_class": "expressway",
                "field": "limit",
                "speed_unit": "kmh",
                "law_value": 70,
                "osm_value": 80,
                "osm_raw": "80",
                "acknowledged": True,
                "statutory_rationale": "Statutory HGV expressway limit verified.",
                "verified_date": "2026-01-15",
            }
        ],
        "overpass_spot_checks": [],
        "taginfo_distributions": [],
    }


def test_cli_audit_format_summary_github_output_append_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report_path = tmp_path / "osm_speed_drift_report.json"
    report_path.write_text(json.dumps(_sample_osm_audit_report_payload()), encoding="utf-8")

    out_file = tmp_path / "github_output.txt"
    out_file.write_bytes(b"existing_key=existing_val\n")
    before_inode = out_file.stat().st_ino

    rc = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "github-output",
            "--report-json",
            str(report_path),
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
        "existing_key=existing_val\nunacknowledged_drift_count=2\nacknowledged_difference_count=1\n"
    )


def test_cli_audit_format_summary_step_summary_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report_path = tmp_path / "osm_speed_drift_report.json"
    report_path.write_text(json.dumps(_sample_osm_audit_report_payload()), encoding="utf-8")

    rc = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.err == ""
    assert captured.out.endswith("\n")
    assert "\r" not in captured.out
    assert captured.out == (
        "### Monthly OSM Speed-Limit Drift Audit Summary\n"
        "\n"
        "- **Countries Checked / Matched:** `50` / `48`\n"
        "- **Unacknowledged Drift Findings:** `2`\n"
        "- **Acknowledged Statutory Differences:** `1`\n"
        "\n"
        "#### Top Unacknowledged Drift Items (verify against official statutes)\n"
        "- `DE` `truck`.`motorway`.`limit`: law=`80` vs osm=`90`\n"
        "- `FR` `car`.`local_road`.`urban_limit`: law=`50` vs osm=`30`\n"
    )


def test_cli_audit_format_summary_issue_body_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    lines = ["# OSM Speed-Limit Drift Audit Report", ""]
    lines.extend(
        f"| `DE` | Germany | `truck` | `motorway` | `limit` | `kmh` | 80 | 90 | `row-{idx:04d}` |"
        for idx in range(900)
    )
    report_md_path = tmp_path / "osm_speed_drift_report.md"
    report_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert len(report_md_path.read_text(encoding="utf-8")) > 58_000

    out_file = tmp_path / "osm_issue_body.md"
    rc = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "issue-body",
            "--report-md",
            str(report_md_path),
            "--max-chars",
            "58000",
            "--artifact-name",
            "osm-speed-drift-report",
            "--out",
            str(out_file),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""
    raw = out_file.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")
    text = raw.decode("utf-8")
    assert len(text) <= 58_000
    assert text.startswith("# OSM Speed-Limit Drift Audit Report\n")
    assert "> **Report truncated** at `<= 58,000` characters" in text
    assert "`osm-speed-drift-report` workflow artifact." in text


def _make_drift_finding(
    iso2: str,
    *,
    law_value: int = 80,
    osm_value: int = 90,
) -> SpeedDriftFinding:
    return SpeedDriftFinding(
        iso2=iso2,
        country_name=f"Country {iso2}",
        vehicle_class="truck",
        lane_speed_class="motorway",
        field="limit",
        speed_unit="kmh",
        law_value=law_value,
        osm_value=osm_value,
        osm_raw=str(osm_value),
        acknowledged=False,
        statutory_rationale=None,
        verified_date=None,
    )


def _sample_osm_audit_report_model(
    *,
    unacknowledged_drifts: list[SpeedDriftFinding] | None = None,
    acknowledged_difference_count: int = 1,
) -> OsmSpeedAuditReport:
    drifts = [] if unacknowledged_drifts is None else unacknowledged_drifts
    return OsmSpeedAuditReport(
        schema_version=1,
        generated_at="2026-12-07T00:00:00Z",
        rules_source="https://westnordost.github.io/osm-legal-default-speeds/legal_default_speeds.json",
        allowlist_path="data/laws/speed_audit_allowlist.json",
        countries_checked=50,
        countries_matched_in_osm=48,
        countries_missing_in_osm=["IS", "MD"],
        unacknowledged_drift_count=len(drifts),
        acknowledged_difference_count=acknowledged_difference_count,
        unacknowledged_drifts=drifts,
        acknowledged_differences=[],
        overpass_spot_checks=[],
        taginfo_distributions=[],
    )


def test_audit_barrel_exports_and_workflow_summary_ast_quarantine() -> None:
    expected = {
        "render_osm_audit_github_outputs",
        "render_osm_audit_issue_body",
        "render_osm_audit_step_summary_markdown",
    }
    assert expected <= set(audit_pkg.__all__)

    workflow_summary_path = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "ets2_realism"
        / "audit"
        / "workflow_summary.py"
    )
    tree = ast.parse(workflow_summary_path.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_modules.add(node.module)

    forbidden_prefixes = (
        "ets2_realism.publish",
        "ets2_realism.fetch",
        "ets2_realism.package",
        "ets2_realism.merge",
        "ets2_realism.validate",
        "openpyxl",
    )
    for mod in imported_modules:
        assert not mod.startswith(forbidden_prefixes), f"Forbidden audit import: {mod}"
    assert "ets2_realism.audit.models" in imported_modules
    assert "ets2_realism.audit.osm_speeds" in imported_modules


def test_render_osm_audit_github_outputs_order_zero_counts_and_guards() -> None:
    nonzero = _sample_osm_audit_report_model(
        unacknowledged_drifts=[_make_drift_finding("DE"), _make_drift_finding("FR")],
        acknowledged_difference_count=3,
    )
    assert render_osm_audit_github_outputs(nonzero) == (
        "unacknowledged_drift_count=2\nacknowledged_difference_count=3\n"
    )

    zero_report = _sample_osm_audit_report_model(
        unacknowledged_drifts=[],
        acknowledged_difference_count=0,
    )
    assert render_osm_audit_github_outputs(zero_report) == (
        "unacknowledged_drift_count=0\nacknowledged_difference_count=0\n"
    )

    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _audit_format_github_output_line("", "1")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _audit_format_github_output_line("bad=key", "1")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _audit_format_github_output_line("bad\nkey", "1")
    with pytest.raises(ValueError, match="Invalid GITHUB_OUTPUT key"):
        _audit_format_github_output_line("bad\rkey", "1")
    with pytest.raises(ValueError, match="must be single-line"):
        _audit_format_github_output_line("unacknowledged_drift_count", "1\ninjected=2")
    with pytest.raises(ValueError, match="must be single-line"):
        _audit_format_github_output_line("unacknowledged_drift_count", "1\rinjected=2")

    forged_lf = OsmSpeedAuditReport.model_construct(
        schema_version=1,
        generated_at="2026-12-07T00:00:00Z",
        rules_source="test",
        allowlist_path=None,
        countries_checked=1,
        countries_matched_in_osm=1,
        countries_missing_in_osm=[],
        unacknowledged_drift_count=cast(int, "1\nevil=9"),
        acknowledged_difference_count=0,
        unacknowledged_drifts=[],
        acknowledged_differences=[],
        overpass_spot_checks=[],
        taginfo_distributions=[],
    )
    with pytest.raises(ValueError, match="must be single-line"):
        render_osm_audit_github_outputs(forged_lf)

    forged_cr = OsmSpeedAuditReport.model_construct(
        schema_version=1,
        generated_at="2026-12-07T00:00:00Z",
        rules_source="test",
        allowlist_path=None,
        countries_checked=1,
        countries_matched_in_osm=1,
        countries_missing_in_osm=[],
        unacknowledged_drift_count=0,
        acknowledged_difference_count=cast(int, "0\revil=9"),
        unacknowledged_drifts=[],
        acknowledged_differences=[],
        overpass_spot_checks=[],
        taginfo_distributions=[],
    )
    with pytest.raises(ValueError, match="must be single-line"):
        render_osm_audit_github_outputs(forged_cr)


def test_render_osm_audit_step_summary_empty_top_n_boundaries_and_ordering() -> None:
    empty_report = _sample_osm_audit_report_model(
        unacknowledged_drifts=[],
        acknowledged_difference_count=2,
    )
    empty_md = render_osm_audit_step_summary_markdown(empty_report)
    assert empty_md == (
        "### Monthly OSM Speed-Limit Drift Audit Summary\n"
        "\n"
        "- **Countries Checked / Matched:** `50` / `48`\n"
        "- **Unacknowledged Drift Findings:** `0`\n"
        "- **Acknowledged Statutory Differences:** `2`\n"
    )
    assert "Top Unacknowledged Drift Items" not in empty_md

    five_codes = ["PL", "CZ", "DE", "FR", "IT"]
    five_report = _sample_osm_audit_report_model(
        unacknowledged_drifts=[
            _make_drift_finding(code, law_value=70 + idx, osm_value=90 + idx)
            for idx, code in enumerate(five_codes)
        ],
        acknowledged_difference_count=0,
    )

    zero_cap_md = render_osm_audit_step_summary_markdown(five_report, top_n=0)
    assert "Top Unacknowledged Drift Items" not in zero_cap_md
    assert "- **Unacknowledged Drift Findings:** `5`\n" in zero_cap_md

    two_cap_md = render_osm_audit_step_summary_markdown(five_report, top_n=2)
    item_lines = [line for line in two_cap_md.splitlines() if line.startswith("- `")]
    assert item_lines == [
        "- `PL` `truck`.`motorway`.`limit`: law=`70` vs osm=`90`",
        "- `CZ` `truck`.`motorway`.`limit`: law=`71` vs osm=`91`",
    ]

    thirty_five_codes = [f"{chr(65 + (i // 26))}{chr(65 + (i % 26))}" for i in range(35)]
    many_report = _sample_osm_audit_report_model(
        unacknowledged_drifts=[
            _make_drift_finding(code, law_value=50 + idx, osm_value=100 + idx)
            for idx, code in enumerate(thirty_five_codes)
        ],
        acknowledged_difference_count=0,
    )
    default_cap_md = render_osm_audit_step_summary_markdown(many_report)
    default_items = [line for line in default_cap_md.splitlines() if line.startswith("- `")]
    assert len(default_items) == 30
    assert default_items[0].startswith(f"- `{thirty_five_codes[0]}` ")
    assert default_items[-1].startswith(f"- `{thirty_five_codes[29]}` ")
    assert f"- `{thirty_five_codes[30]}` " not in default_cap_md

    full_md = render_osm_audit_step_summary_markdown(many_report, top_n=35)
    full_items = [line for line in full_md.splitlines() if line.startswith("- `")]
    assert len(full_items) == 35

    with pytest.raises(ValueError, match="top_n must be >= 0"):
        render_osm_audit_step_summary_markdown(five_report, top_n=-1)
    with pytest.raises(ValueError, match="top_n must be >= 0"):
        render_osm_audit_step_summary_markdown(five_report, top_n=True)
    with pytest.raises(ValueError, match="top_n must be >= 0"):
        render_osm_audit_step_summary_markdown(five_report, top_n=False)


def test_render_osm_audit_step_summary_sanitizes_drift_fields() -> None:
    dirty_finding = SpeedDriftFinding.model_construct(
        iso2="D<E>`\nX",
        country_name="Germany",
        vehicle_class=cast(object, "truck`|[x](y)"),
        lane_speed_class=cast(object, "motorway<script>"),
        field=cast(object, "limit![img](u)\r\nz"),
        speed_unit="kmh",
        law_value=cast(int, "80`|<>"),
        osm_value=cast(int, "90[a]\nb"),
        osm_raw="90",
        acknowledged=False,
        statutory_rationale=None,
        verified_date=None,
    )
    dirty_report = OsmSpeedAuditReport.model_construct(
        schema_version=1,
        generated_at="2026-12-07T00:00:00Z",
        rules_source="test",
        allowlist_path=None,
        countries_checked=1,
        countries_matched_in_osm=1,
        countries_missing_in_osm=[],
        unacknowledged_drift_count=1,
        acknowledged_difference_count=0,
        unacknowledged_drifts=[dirty_finding],
        acknowledged_differences=[],
        overpass_spot_checks=[],
        taginfo_distributions=[],
    )
    rendered = render_osm_audit_step_summary_markdown(dirty_report)
    assert "<script>" not in rendered
    assert "![img](" not in rendered
    assert "[x](" not in rendered
    assert "\r" not in rendered
    item_lines = [line for line in rendered.splitlines() if line.startswith("- `")]
    assert len(item_lines) == 1
    assert "&lt;" in item_lines[0]
    assert "\\|" in item_lines[0]
    assert "!\\[img\\](" in item_lines[0]
    assert "90\\[a\\] b" in item_lines[0]


def test_render_osm_audit_issue_body_passthrough_truncation_crlf_and_bounds() -> None:
    short_crlf = "# Short Report\r\nLine 2\rLine 3"
    short_out = render_osm_audit_issue_body(short_crlf)
    assert short_out == "# Short Report\nLine 2\nLine 3\n"
    assert "\r" not in short_out

    rows = ["# OSM Speed-Limit Drift Audit Report", "", "| ISO2 | Detail |", "|------|--------|"]
    rows.extend(f"| `DE` | row-{idx:04d}-{'x' * 60} |" for idx in range(1000))
    huge_md = "\r\n".join(rows) + "\r\n"
    assert len(huge_md) > 58_000

    truncated = render_osm_audit_issue_body(
        huge_md,
        max_chars=58_000,
        artifact_name="custom-audit-artifact",
    )
    assert "\r" not in truncated
    assert truncated.endswith("\n")
    assert len(truncated) <= 58_000
    assert "`custom-audit-artifact` workflow artifact." in truncated
    assert "> **Report truncated** at `<= 58,000` characters" in truncated
    before_footer = truncated.split("\n\n---\n\n", 1)[0]
    assert before_footer.splitlines()[-1].endswith("|")

    sanitized_artifact = render_osm_audit_issue_body(
        huge_md,
        max_chars=58_000,
        artifact_name="bad`name<script>\ninjected",
    )
    assert "<script>" not in sanitized_artifact
    assert "`bad'name&lt;script&gt; injected` workflow artifact." in sanitized_artifact

    for invalid_max in (0, -1, -58_000, True, False):
        with pytest.raises(ValueError, match="max_chars must be > 0"):
            render_osm_audit_issue_body("# Report\n", max_chars=invalid_max)


def test_cli_audit_format_summary_missing_and_corrupt_inputs_fail_fast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rc_step = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(tmp_path / "missing_report.json"),
        ]
    )
    cap_step = capsys.readouterr()
    assert rc_step == 1
    assert "error:" in cap_step.err

    rc_gh = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "github-output",
            "--report-json",
            str(tmp_path / "missing_report.json"),
        ]
    )
    cap_gh = capsys.readouterr()
    assert rc_gh == 1
    assert "error:" in cap_gh.err

    rc_md = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "issue-body",
            "--report-md",
            str(tmp_path / "missing_report.md"),
        ]
    )
    cap_md = capsys.readouterr()
    assert rc_md == 1
    assert "error:" in cap_md.err

    for raw_bad in ("{bad", "[]", "{}"):
        bad_json = tmp_path / "bad_report.json"
        bad_json.write_text(raw_bad, encoding="utf-8")
        for mode in ("step-summary", "github-output"):
            rc_bad = main(
                [
                    "audit",
                    "format-summary",
                    "--mode",
                    mode,
                    "--report-json",
                    str(bad_json),
                ]
            )
            cap_bad = capsys.readouterr()
            assert rc_bad == 1
            assert "error:" in cap_bad.err


def test_cli_audit_format_summary_bounds_and_append_without_out_validation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report_path = tmp_path / "osm_speed_drift_report.json"
    report_path.write_text(json.dumps(_sample_osm_audit_report_payload()), encoding="utf-8")
    md_path = tmp_path / "osm_speed_drift_report.md"
    md_path.write_text("# Report\n", encoding="utf-8")

    for bad_max in ("0", "-10"):
        rc_max = main(
            [
                "audit",
                "format-summary",
                "--mode",
                "issue-body",
                "--report-md",
                str(md_path),
                "--max-chars",
                bad_max,
            ]
        )
        cap_max = capsys.readouterr()
        assert rc_max == 1
        assert "error: --max-chars must be > 0" in cap_max.err

    rc_top = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
            "--top-n",
            "-1",
        ]
    )
    cap_top = capsys.readouterr()
    assert rc_top == 1
    assert "error: --top-n must be >= 0" in cap_top.err

    rc_append = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
            "--append",
        ]
    )
    cap_append = capsys.readouterr()
    assert rc_append == 1
    assert cap_append.err.strip() == "error: --append requires --out"

    rc_zero_top = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
            "--top-n",
            "0",
        ]
    )
    cap_zero_top = capsys.readouterr()
    assert rc_zero_top == 0
    assert cap_zero_top.err == ""
    assert "Top Unacknowledged Drift Items" not in cap_zero_top.out


def test_cli_audit_format_summary_out_atomic_overwrite_append_inode_and_oserror(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report_path = tmp_path / "osm_speed_drift_report.json"
    report_path.write_text(json.dumps(_sample_osm_audit_report_payload()), encoding="utf-8")

    out_file = tmp_path / "audit_summary.md"
    out_file.write_bytes(b"stale content\r\n")

    rc_overwrite = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
            "--out",
            str(out_file),
        ]
    )
    cap_overwrite = capsys.readouterr()
    assert rc_overwrite == 0
    assert cap_overwrite.out == ""
    assert cap_overwrite.err == ""
    raw_overwrite = out_file.read_bytes()
    assert not raw_overwrite.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_overwrite
    assert raw_overwrite.endswith(b"\n")
    assert b"stale content" not in raw_overwrite
    assert raw_overwrite.decode("utf-8").startswith(
        "### Monthly OSM Speed-Limit Drift Audit Summary\n"
    )

    before_inode = out_file.stat().st_ino
    rc_append = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "step-summary",
            "--report-json",
            str(report_path),
            "--top-n",
            "0",
            "--out",
            str(out_file),
            "--append",
        ]
    )
    cap_append = capsys.readouterr()
    assert rc_append == 0
    assert cap_append.out == ""
    assert cap_append.err == ""
    assert out_file.stat().st_ino == before_inode
    raw_appended = out_file.read_bytes()
    assert b"\r" not in raw_appended
    appended_text = raw_appended.decode("utf-8")
    assert appended_text.count("### Monthly OSM Speed-Limit Drift Audit Summary") == 2

    md_path = tmp_path / "osm_speed_drift_report.md"
    md_path.write_text("# Report\n", encoding="utf-8")
    out_dir = tmp_path / "out_is_dir"
    out_dir.mkdir()
    rc_dir = main(
        [
            "audit",
            "format-summary",
            "--mode",
            "issue-body",
            "--report-md",
            str(md_path),
            "--out",
            str(out_dir),
        ]
    )
    cap_dir = capsys.readouterr()
    assert rc_dir == 1
    assert "error:" in cap_dir.err


def test_review_fixes_issue_body_max_chars_backslash_sanitizer_and_exports() -> None:
    """Verify WR-01 exact/small max_chars bounds, WR-02 backslash escape, and IN-01 exports."""
    import ets2_realism.publish as publish_pkg
    import ets2_realism.publish.workflow_summary as publish_ws

    assert "load_fetch_summary_json" in publish_ws.__all__
    assert "load_fetch_summary_json" in publish_pkg.__all__

    # WR-01: exact-length input without trailing LF and small caps never exceed max_chars
    exact = render_osm_audit_issue_body("x" * 58_000, max_chars=58_000)
    assert len(exact) <= 58_000
    assert exact.endswith("\n")

    small = render_osm_audit_issue_body("A" * 200 + "\n", max_chars=50)
    assert len(small) <= 50
    assert small.endswith("\n")

    tiny = render_osm_audit_issue_body("hello", max_chars=1)
    assert tiny == "\n"

    # WR-02: backslash-escape bypass neutralized in both publish and audit sanitizers
    fetch_summary = {
        "updated_countries": 1,
        "locked_countries": 0,
        "stale_tier3_countries": 0,
        "alerts": [
            {
                "scope": r"DE\|cell",
                "code": "FX_WARN",
                "detail": r"\[click\](https://evil.example) col1\|col2",
            }
        ],
    }
    pub_md = render_fetch_step_summary_markdown(fetch_summary)
    assert r"\\\[click\\\]" in pub_md
    assert r"col1\\\|col2" in pub_md
    assert r"DE\\\|cell" in pub_md

    dirty_finding = SpeedDriftFinding.model_construct(
        iso2="DE",
        country_name="Germany",
        vehicle_class=cast(object, "car"),
        lane_speed_class=cast(object, "motorway"),
        field=cast(object, r"\[click\](https://evil.example)"),
        speed_unit="kmh",
        law_value=cast(int, r"100\|bad"),
        osm_value=120,
        osm_raw="120",
        acknowledged=False,
        statutory_rationale=None,
        verified_date=None,
    )
    audit_report = _sample_osm_audit_report_model(
        unacknowledged_drifts=[dirty_finding],
        acknowledged_difference_count=0,
    )
    audit_md = render_osm_audit_step_summary_markdown(audit_report)
    assert r"\\\[click\\\]" in audit_md
    assert r"100\\\|bad" in audit_md


def _sample_gate_report(
    *,
    allow: bool = False,
    blocking_reasons: list[GateFinding] | None = None,
    overridden_anomaly_reasons: list[GateFinding] | None = None,
) -> AnomalyGateReport:
    return AnomalyGateReport(
        allow=allow,
        exit_code=0 if allow else 2,
        max_core_fallbacks=6,
        core_runtime_fallback_count=2,
        core_runtime_fallback_iso2s=["DE", "FR"],
        core_seeded_fallback_iso2s=[],
        eu_tier1_feeds_succeeded=8,
        validation_reports_checked=2,
        allow_core_anomalies=bool(overridden_anomaly_reasons),
        blocking_reasons=[] if blocking_reasons is None else blocking_reasons,
        overridden_anomaly_reasons=(
            [] if overridden_anomaly_reasons is None else overridden_anomaly_reasons
        ),
        informational_warnings=[],
    )


def _sample_publish_receipt(
    *,
    edition: Season = "summer",
    ok: bool = True,
    publishedfileid: int = 3400000001,
    auth_failure_reason: str | None = None,
    error_summary: str | None = None,
    diagnostics: list[str] | None = None,
    smoke_probe: SmokeProbeResult | None = None,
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
            payload_sha256="a" * 64,
            package_version="1.62-2026.51",
            diagnostics=[] if diagnostics is None else diagnostics,
            smoke_probe=smoke_probe,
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
        auth_failure_reason=auth_failure_reason or "access_denied",
        error_summary=error_summary or "Access Denied during SteamCMD upload",
        payload_sha256="b" * 64,
        package_version="1.62-2026.51",
        diagnostics=[] if diagnostics is None else diagnostics,
        smoke_probe=smoke_probe,
    )


def _sample_finalization_result(
    *,
    advanced: list[Season] | None = None,
    snapshot_only: list[Season] | None = None,
    retained: list[Season] | None = None,
    failed: list[Season] | None = None,
) -> LedgerFinalizationResult:
    summer_state = PublishedEditionState(
        anchor_date="2026-07-15",
        baseline_game_version="1.62.3.3",
        country_count=36,
        file_count=76,
        package_version="1.62-2026.51",
        payload_sha256="a" * 64,
        snapshot_sha256="b" * 64,
    )
    return LedgerFinalizationResult(
        ledger=PublishedLedger(editions={"summer": summer_state}),
        ledger_changed=bool(advanced or snapshot_only),
        wrote_ledger=bool(advanced or snapshot_only),
        advanced_editions=[] if advanced is None else advanced,
        snapshot_only_advanced_editions=[] if snapshot_only is None else snapshot_only,
        retained_editions=[] if retained is None else retained,
        failed_editions=[] if failed is None else failed,
        promoted_changelogs=[],
    )


def test_publish_workflow_summary_zero_circular_imports_exports_and_purity() -> None:
    assert publish_ws.DEFAULT_ALERT_ISSUE_MAX_CHARS == 58_000
    assert "DEFAULT_ALERT_ISSUE_MAX_CHARS" in publish_ws.__all__
    assert "render_publish_alert_issue_markdown" in publish_ws.__all__
    assert publish_ws.__all__ == sorted(
        publish_ws.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )

    ws_path = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "ets2_realism"
        / "publish"
        / "workflow_summary.py"
    )
    tree = ast.parse(ws_path.read_text(encoding="utf-8"))

    # No top-level runtime import of ets2_realism.publish.gate (only allowed inside TYPE_CHECKING)
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "ets2_realism.publish.gate":
            raise AssertionError("Top-level import of publish.gate creates a circular import")
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                assert alias.name != "ets2_realism.publish.gate"

    # Zero print() or logging in publish/workflow_summary.py
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name != "logging"
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            assert node.module != "logging"
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            raise AssertionError("Domain module publish/workflow_summary.py must not call print()")


def test_render_publish_alert_issue_markdown_gate_receipts_ledger_and_no_raw_logs() -> None:
    gate = _sample_gate_report(
        allow=False,
        blocking_reasons=[
            GateFinding(
                code="00001",
                severity="blocking",
                scope="universal/manifest.sii",
                detail="[summer] ERROR 00001: Invalid manifest token",
            )
        ],
        overridden_anomaly_reasons=[
            GateFinding(
                code="price_jump_rejected",
                severity="blocking",
                scope="DE",
                detail="Diesel price jumped 31%",
            )
        ],
    )
    summer_ok = _sample_publish_receipt(
        edition="summer",
        ok=True,
        publishedfileid=3400000001,
        diagnostics=["RAW_STEAMCMD_STDOUT_SUMMER_DO_NOT_LEAK", "Logged in OK"],
    )
    winter_fail = _sample_publish_receipt(
        edition="winter",
        ok=False,
        publishedfileid=3400000002,
        auth_failure_reason="cached_credentials_missing",
        error_summary="Cached credentials expired; refresh required",
        diagnostics=["RAW_STEAMCMD_STDERR_WINTER_DO_NOT_LEAK", "Login Failure"],
    )
    finalization = _sample_finalization_result(
        advanced=["summer"],
        retained=["winter"],
        failed=["winter"],
    )

    # 2 receipts + gate + ledger + jobs + run_url
    rendered_two = publish_ws.render_publish_alert_issue_markdown(
        gate_report=gate,
        receipts=[summer_ok, winter_fail],
        finalization_result=finalization,
        summer_job_result="success",
        winter_job_result="failure",
        run_url="https://github.com/MissionWAR/ets2-country-realism/actions/runs/987654",
        cloud_phase_b_enabled=True,
    )
    assert rendered_two.startswith("## Workshop Publish Alert\n")
    assert rendered_two.endswith("\n")
    assert "\r" not in rendered_two
    assert len(rendered_two) <= publish_ws.DEFAULT_ALERT_ISSUE_MAX_CHARS
    assert "00001" in rendered_two
    assert "price_jump_rejected" in rendered_two
    assert "3400000001" in rendered_two
    assert "3400000002" in rendered_two
    assert "cached_credentials_missing" in rendered_two
    assert "Cached credentials expired; refresh required" in rendered_two
    assert "success" in rendered_two
    assert "failure" in rendered_two
    assert "https://github.com/MissionWAR/ets2-country-realism/actions/runs/987654" in rendered_two
    assert "summer" in rendered_two
    assert "winter" in rendered_two
    assert "RAW_STEAMCMD_STDOUT_SUMMER_DO_NOT_LEAK" not in rendered_two
    assert "RAW_STEAMCMD_STDERR_WINTER_DO_NOT_LEAK" not in rendered_two

    # 0 receipts
    rendered_zero = publish_ws.render_publish_alert_issue_markdown(
        gate_report=gate,
        receipts=(),
        cloud_phase_b_enabled=False,
    )
    assert rendered_zero.startswith("## Workshop Publish Alert\n")
    assert rendered_zero.endswith("\n")
    assert "No SteamCMD publish receipts" in rendered_zero

    # 1 receipt
    rendered_one = publish_ws.render_publish_alert_issue_markdown(
        receipts=[winter_fail],
        winter_job_result="failure",
        cloud_phase_b_enabled=True,
    )
    assert "3400000002" in rendered_one
    assert "3400000001" not in rendered_one
    assert "RAW_STEAMCMD_STDERR_WINTER_DO_NOT_LEAK" not in rendered_one


def test_render_publish_alert_issue_markdown_sanitizes_injections_and_truncates_cleanly() -> None:
    dirty_gate = _sample_gate_report(
        allow=False,
        blocking_reasons=[
            GateFinding(
                code="bad`code|<script>",
                severity="blocking",
                scope="![px](https://evil.example/a.png)",
                detail="[click](https://evil.example) a|b `cmd`\r\nsecond line",
            )
        ],
        overridden_anomaly_reasons=[
            GateFinding(
                code="ovr`code",
                severity="blocking",
                scope="DE\\|cell",
                detail="<img src=x onerror=alert(1)>",
            )
        ],
    )
    dirty_receipt = _sample_publish_receipt(
        edition="winter",
        ok=False,
        auth_failure_reason="bad`reason<script>\r\nnext",
        error_summary="![x](https://evil.example) `pipe|test` <script>boom</script>",
        diagnostics=["NEVER_EMIT_THIS_DIAGNOSTIC"],
    )

    sanitized = publish_ws.render_publish_alert_issue_markdown(
        gate_report=dirty_gate,
        receipts=[dirty_receipt],
        summer_job_result="ok|<script>",
        winter_job_result="fail`[x](y)",
        run_url="https://github.com/org/repo/actions/runs/1 [evil](https://evil.example)<script>",
        cloud_phase_b_enabled=True,
    )
    assert "<script>" not in sanitized
    assert "<img " not in sanitized
    assert "![px](" not in sanitized
    assert "![x](" not in sanitized
    assert "[click](" not in sanitized
    assert "[evil](" not in sanitized
    assert "NEVER_EMIT_THIS_DIAGNOSTIC" not in sanitized
    assert "\r" not in sanitized
    assert sanitized.endswith("\n")

    # Oversized alert body truncates cleanly to <= max_chars with notice & LF
    huge_gate = _sample_gate_report(
        allow=False,
        blocking_reasons=[
            GateFinding(
                code=f"ERR_{idx:04d}",
                severity="blocking",
                scope="universal/def/country/germany.sui",
                detail=f"Finding {idx:04d}: " + ("x" * 160),
            )
            for idx in range(500)
        ],
    )
    truncated_default = publish_ws.render_publish_alert_issue_markdown(
        gate_report=huge_gate,
        cloud_phase_b_enabled=True,
    )
    assert len(truncated_default) <= publish_ws.DEFAULT_ALERT_ISSUE_MAX_CHARS
    assert truncated_default.endswith("\n")
    assert "\r" not in truncated_default
    assert "truncated" in truncated_default.lower()

    truncated_small = publish_ws.render_publish_alert_issue_markdown(
        gate_report=huge_gate,
        max_chars=512,
    )
    assert len(truncated_small) <= 512
    assert truncated_small.endswith("\n")
    assert "\r" not in truncated_small
    assert "truncated" in truncated_small.lower()

    for bad_max in (0, -1, 255, True, False):
        with pytest.raises(ValueError, match="max_chars"):
            publish_ws.render_publish_alert_issue_markdown(max_chars=bad_max)


def test_render_release_pr_body_markdown_backward_compat_and_phase_b_modes() -> None:
    fetch_payload = _sample_fetch_summary_payload()
    baseline_one_arg = render_release_pr_body_markdown(fetch_payload)
    assert (
        "### Maintainer Handoff Checklist (Manual SCS Workshop Uploader — AppID 421800)\n"
        in baseline_one_arg
    )
    assert "\n### Circuit-Breaker & Staleness Alerts\n" in baseline_one_arg

    # Default keyword values stay byte-identical to 1-arg call
    assert (
        render_release_pr_body_markdown(
            fetch_payload,
            gate_report=None,
            finalization_result=None,
            receipts=(),
            cloud_phase_b_enabled=False,
            run_url=None,
        )
        == baseline_one_arg
    )

    summer_ok = _sample_publish_receipt(
        edition="summer",
        ok=True,
        publishedfileid=3400000001,
        diagnostics=["RAW_PR_DIAG_SUMMER_NEVER_LEAK"],
    )
    winter_ok = _sample_publish_receipt(
        edition="winter",
        ok=True,
        publishedfileid=3400000002,
        diagnostics=["RAW_PR_DIAG_WINTER_NEVER_LEAK"],
    )
    winter_fail = _sample_publish_receipt(
        edition="winter",
        ok=False,
        publishedfileid=3400000002,
        auth_failure_reason="rate_limit_exceeded",
        error_summary="Rate Limit Exceeded <script>bad</script>",
        diagnostics=["RAW_PR_DIAG_FAIL_NEVER_LEAK"],
    )

    # Full Cloud Phase B success (2 receipts)
    ok_gate = _sample_gate_report(allow=True)
    ok_fin = _sample_finalization_result(advanced=["summer", "winter"])
    pr_success = render_release_pr_body_markdown(
        fetch_payload,
        gate_report=ok_gate,
        finalization_result=ok_fin,
        receipts=[summer_ok, winter_ok],
        cloud_phase_b_enabled=True,
        run_url="https://github.com/MissionWAR/ets2-country-realism/actions/runs/555",
    )
    assert pr_success.endswith("\n")
    assert "\r" not in pr_success
    assert "ALLOW" in pr_success
    assert "3400000001" in pr_success
    assert "3400000002" in pr_success
    assert "https://github.com/MissionWAR/ets2-country-realism/actions/runs/555" in pr_success
    assert "RAW_PR_DIAG_SUMMER_NEVER_LEAK" not in pr_success
    assert "RAW_PR_DIAG_WINTER_NEVER_LEAK" not in pr_success

    # Partial Cloud Phase B failure (Summer ok, Winter failed -> fallback checklist)
    partial_fin = _sample_finalization_result(
        advanced=["summer"],
        retained=["winter"],
        failed=["winter"],
    )
    pr_partial = render_release_pr_body_markdown(
        fetch_payload,
        gate_report=ok_gate,
        finalization_result=partial_fin,
        receipts=[summer_ok, winter_fail],
        cloud_phase_b_enabled=True,
        run_url="https://github.com/org/repo/actions/runs/556 <script>x</script>",
    )
    assert "<script>" not in pr_partial
    assert "rate_limit_exceeded" in pr_partial
    assert "421800" in pr_partial or "local-sync" in pr_partial
    assert "RAW_PR_DIAG_FAIL_NEVER_LEAK" not in pr_partial

    # Gate-blocked 0-receipt fallback & 1-receipt case
    blocked_gate = _sample_gate_report(
        allow=False,
        blocking_reasons=[
            GateFinding(
                code="core_fallback_threshold_exceeded",
                severity="blocking",
                scope="core_36",
                detail="7 Core fallbacks exceeded limit of 6",
            )
        ],
    )
    pr_blocked = render_release_pr_body_markdown(
        None,
        gate_report=blocked_gate,
        receipts=(),
        cloud_phase_b_enabled=True,
    )
    assert "BLOCKED" in pr_blocked
    assert "core_fallback_threshold_exceeded" in pr_blocked

    pr_one_receipt = render_release_pr_body_markdown(
        None,
        gate_report=ok_gate,
        receipts=[summer_ok],
        cloud_phase_b_enabled=True,
    )
    assert "3400000001" in pr_one_receipt
    assert "3400000002" not in pr_one_receipt

    # 6-key GITHUB_OUTPUT contract stays exact
    outputs = render_release_github_outputs(_sample_release_summary_model())
    assert len(outputs.strip().splitlines()) == 6


def test_pr_body_pre_receipt_job_failure_uses_fallback_and_truncates_at_max_chars(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """WR-05: pre-receipt job failure switches to fallback checklist and caps PR body length."""
    summer_ok = _sample_publish_receipt(edition="summer", ok=True, publishedfileid=3400000001)
    ok_gate = _sample_gate_report(allow=True)
    # Winter failed BEFORE steamcmd-run wrote a receipt -> retained_editions=['winter'], failed=[]
    fin_retained = _sample_finalization_result(
        advanced=["summer"],
        retained=["winter"],
        failed=[],
    )

    pr_pre_receipt_fail = render_release_pr_body_markdown(
        None,
        gate_report=ok_gate,
        finalization_result=fin_retained,
        receipts=[summer_ok],
        cloud_phase_b_enabled=True,
        summer_job_result="success",
        winter_job_result="failure",
    )
    assert "Cloud Workshop publish succeeded" not in pr_pre_receipt_fail
    assert "### Maintainer Fallback Checklist" in pr_pre_receipt_fail
    assert "- **Summer Publish Job:** `success`" in pr_pre_receipt_fail
    assert "- **Winter Publish Job:** `failure`" in pr_pre_receipt_fail

    # Oversized gate report truncates cleanly <= max_chars (well below GitHub's 65,536-char limit)
    huge_findings = [
        GateFinding(
            code=f"finding_{idx:04d}",
            severity="blocking",
            scope="core_36",
            detail="X" * 200,
        )
        for idx in range(500)
    ]
    huge_gate = _sample_gate_report(allow=False, blocking_reasons=huge_findings)
    capped_default = render_release_pr_body_markdown(
        None,
        gate_report=huge_gate,
        cloud_phase_b_enabled=True,
    )
    assert len(capped_default) <= 58_000
    assert capped_default.endswith("\n")
    assert "PR body truncated" in capped_default

    # CLI --mode pr-body forwards --summer-job-result, --winter-job-result, and --max-chars
    summer_receipt_path = tmp_path / "summer-receipt.json"
    summer_receipt_path.write_text(
        json.dumps(summer_ok.model_dump(mode="json")),
        encoding="utf-8",
    )
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps(ok_gate.model_dump(mode="json")),
        encoding="utf-8",
    )
    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "pr-body",
            "--fetch-summary",
            str(tmp_path / "missing_fetch.json"),
            "--gate-report",
            str(gate_path),
            "--receipt",
            str(summer_receipt_path),
            "--cloud-phase-b",
            "--summer-job-result",
            "success",
            "--winter-job-result",
            "failure",
            "--max-chars",
            "1200",
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0
    assert "Cloud Workshop publish succeeded" not in cap.out
    assert "### Maintainer Fallback Checklist" in cap.out
    assert len(cap.out) <= 1200


def test_render_publish_receipt_step_summary_smoke_probe_and_v20_omission_parity() -> None:
    """D-15: receipt-summary renders compact smoke_probe telemetry and omits it when None."""
    receipt_none = _sample_publish_receipt(
        edition="summer",
        ok=True,
        diagnostics=["Committing update...Success."],
        smoke_probe=None,
    )
    rendered_none = render_publish_receipt_step_summary_markdown(receipt_none)
    assert "\r" not in rendered_none
    assert rendered_none.endswith("\n")
    assert "Smoke Probe" not in rendered_none
    assert rendered_none == (
        "### SteamCMD Workshop Publish Receipt (Summer)\n"
        "\n"
        "- **Status:** `PASS`\n"
        "- **Edition / Layout / Auth Mode:** `summer` / `dir` / `totp`\n"
        "- **PublishedFileID:** `3400000001`\n"
        "- **Exit Codes (Bootstrap / Upload):** `0` / `0`\n"
        "- **Proof Checks:** `success_confirmed=true`, `publishedfileid_confirmed=true`, "
        "`vdf_publishedfileid_matched=true`\n"
        "- **Package Version:** `1.62-2026.51`\n"
        "- **Payload SHA-256:** `" + ("a" * 64) + "`\n"
        "\n"
        "#### Allowlisted Diagnostics\n"
        "- Committing update...Success.\n"
    )

    verified_probe = SmokeProbeResult(
        publishedfileid=3400000001,
        status="verified",
        verified=True,
        strict=False,
        pre_time_updated=1_700_000_000,
        post_time_updated=1_700_000_120,
        attempts=2,
        http_status=200,
        steam_result=1,
        detail=None,
    )
    rendered_verified = render_publish_receipt_step_summary_markdown(
        _sample_publish_receipt(
            edition="summer",
            ok=True,
            diagnostics=["Committing update...Success."],
            smoke_probe=verified_probe,
        )
    )
    assert "\r" not in rendered_verified
    assert "- **Smoke Probe:** " in rendered_verified
    assert "`verified`" in rendered_verified
    assert "pre=`1700000000` -> post=`1700000120`" in rendered_verified
    assert "attempts=`2`" in rendered_verified
    assert "strict=`false`" in rendered_verified
    assert rendered_verified.index("- **Smoke Probe:**") < rendered_verified.index(
        "#### Allowlisted Diagnostics"
    )

    stale_probe = SmokeProbeResult(
        publishedfileid=3400000001,
        status="stale_timestamp",
        verified=False,
        strict=False,
        pre_time_updated=1_700_000_000,
        post_time_updated=1_700_000_000,
        attempts=5,
        http_status=200,
        steam_result=1,
        detail="Steam Web API time_updated remained unchanged after 5 attempts",
    )
    rendered_stale = render_publish_receipt_step_summary_markdown(
        _sample_publish_receipt(edition="summer", ok=True, smoke_probe=stale_probe)
    )
    assert "`stale_timestamp`" in rendered_stale
    assert "pre=`1700000000` -> post=`1700000000`" in rendered_stale
    assert "attempts=`5`" in rendered_stale
    assert "Steam Web API time_updated remained unchanged after 5 attempts" in rendered_stale

    inaccessible_probe = SmokeProbeResult(
        publishedfileid=3400000002,
        status="inaccessible_or_private",
        verified=False,
        strict=False,
        pre_time_updated=None,
        post_time_updated=None,
        attempts=1,
        http_status=200,
        steam_result=9,
        detail="Steam Web API returned result=9 (item hidden, private, or not found)",
    )
    rendered_inaccessible = render_publish_receipt_step_summary_markdown(
        _sample_publish_receipt(
            edition="winter",
            ok=True,
            publishedfileid=3400000002,
            smoke_probe=inaccessible_probe,
        )
    )
    assert "`inaccessible_or_private`" in rendered_inaccessible
    assert "pre=`none` -> post=`none`" in rendered_inaccessible
    assert "attempts=`1`" in rendered_inaccessible
    assert "result=9" in rendered_inaccessible

    skipped_probe = SmokeProbeResult(
        publishedfileid=3400000002,
        status="skipped",
        verified=False,
        strict=True,
        pre_time_updated=1_700_000_050,
        post_time_updated=None,
        attempts=0,
        http_status=None,
        steam_result=None,
        detail="Skipped post-upload smoke probe because SteamCMD upload did not succeed.",
    )
    rendered_skipped = render_publish_receipt_step_summary_markdown(
        _sample_publish_receipt(
            edition="winter",
            ok=False,
            publishedfileid=3400000002,
            smoke_probe=skipped_probe,
        )
    )
    assert "`skipped`" in rendered_skipped
    assert "pre=`1700000050` -> post=`none`" in rendered_skipped
    assert "attempts=`0`" in rendered_skipped
    assert "strict=`true`" in rendered_skipped
    assert "Skipped post-upload smoke probe" in rendered_skipped


def test_render_pr_body_and_alert_issue_smoke_probe_telemetry_and_omission_parity() -> None:
    """D-15: pr-body and alert-issue bullets render smoke_probe metadata and omit when None."""
    receipt_none = _sample_publish_receipt(
        edition="summer",
        ok=True,
        publishedfileid=3400000001,
        smoke_probe=None,
    )
    pr_without_probe = render_release_pr_body_markdown(
        None,
        gate_report=_sample_gate_report(allow=True),
        receipts=[receipt_none],
        cloud_phase_b_enabled=True,
    )
    alert_without_probe = publish_ws.render_publish_alert_issue_markdown(
        gate_report=_sample_gate_report(allow=False),
        receipts=[receipt_none],
        cloud_phase_b_enabled=True,
    )
    assert "smoke_probe=" not in pr_without_probe
    assert "smoke_probe=" not in alert_without_probe

    summer_verified = _sample_publish_receipt(
        edition="summer",
        ok=True,
        publishedfileid=3400000001,
        diagnostics=["RAW_SUMMER_DIAG_NEVER_LEAK"],
        smoke_probe=SmokeProbeResult(
            publishedfileid=3400000001,
            status="verified",
            verified=True,
            strict=False,
            pre_time_updated=1_700_000_000,
            post_time_updated=1_700_000_090,
            attempts=2,
            http_status=200,
            steam_result=1,
            detail=None,
        ),
    )
    winter_strict_stale = SteamCmdPublishReceipt(
        edition="winter",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3400000002,
        ok=False,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        error_summary="Strict smoke probe failed (stale_timestamp)",
        payload_sha256="b" * 64,
        package_version="1.62-2026.51",
        diagnostics=["RAW_WINTER_DIAG_NEVER_LEAK"],
        smoke_probe=SmokeProbeResult(
            publishedfileid=3400000002,
            status="stale_timestamp",
            verified=False,
            strict=True,
            pre_time_updated=1_700_000_100,
            post_time_updated=1_700_000_100,
            attempts=5,
            http_status=200,
            steam_result=1,
            detail="time_updated remained stale",
        ),
    )
    winter_inaccessible = _sample_publish_receipt(
        edition="winter",
        ok=True,
        publishedfileid=3400000002,
        smoke_probe=SmokeProbeResult(
            publishedfileid=3400000002,
            status="inaccessible_or_private",
            verified=False,
            strict=False,
            pre_time_updated=None,
            post_time_updated=None,
            attempts=1,
            http_status=200,
            steam_result=9,
            detail="result=9 hidden item",
        ),
    )
    winter_skipped = _sample_publish_receipt(
        edition="winter",
        ok=False,
        publishedfileid=3400000002,
        smoke_probe=SmokeProbeResult(
            publishedfileid=3400000002,
            status="skipped",
            verified=False,
            strict=False,
            pre_time_updated=1_700_000_010,
            post_time_updated=None,
            attempts=0,
            http_status=None,
            steam_result=None,
            detail="Skipped after upload failure",
        ),
    )

    pr_body = render_release_pr_body_markdown(
        None,
        gate_report=_sample_gate_report(allow=True),
        receipts=[summer_verified, winter_strict_stale],
        cloud_phase_b_enabled=True,
    )
    assert "smoke_probe=`verified`" in pr_body
    assert "pre=`1700000000` -> post=`1700000090`" in pr_body
    assert "smoke_probe=`stale_timestamp`" in pr_body
    assert "pre=`1700000100` -> post=`1700000100`" in pr_body
    assert "time_updated remained stale" in pr_body
    assert "RAW_SUMMER_DIAG_NEVER_LEAK" not in pr_body
    assert "RAW_WINTER_DIAG_NEVER_LEAK" not in pr_body
    assert "\r" not in pr_body

    alert_body = publish_ws.render_publish_alert_issue_markdown(
        gate_report=_sample_gate_report(allow=True),
        receipts=[summer_verified, winter_inaccessible, winter_skipped],
        cloud_phase_b_enabled=True,
    )
    assert "smoke_probe=`verified`" in alert_body
    assert "smoke_probe=`inaccessible_or_private`" in alert_body
    assert "pre=`none` -> post=`none`" in alert_body
    assert "result=9 hidden item" in alert_body
    assert "smoke_probe=`skipped`" in alert_body
    assert "pre=`1700000010` -> post=`none`" in alert_body
    assert "Skipped after upload failure" in alert_body
    assert "RAW_SUMMER_DIAG_NEVER_LEAK" not in alert_body
    assert "\r" not in alert_body


def test_workflow_summary_smoke_probe_sanitization_and_length_bounds() -> None:
    """PROBE-03 encoding/sanitization edge: neutralize HTML/Markdown/CR/LF and cap lengths."""
    adversarial_detail = "`backticks` <script>alert(1)</script> | [link](x) \r\n newline"
    probe = SmokeProbeResult(
        publishedfileid=3400000001,
        status="api_error",
        verified=False,
        strict=False,
        pre_time_updated=1_700_000_000,
        post_time_updated=None,
        attempts=3,
        http_status=503,
        steam_result=None,
        detail=adversarial_detail,
    )
    receipt = _sample_publish_receipt(edition="summer", ok=True, smoke_probe=probe)

    step_md = render_publish_receipt_step_summary_markdown(receipt)
    pr_md = render_release_pr_body_markdown(
        None,
        gate_report=_sample_gate_report(allow=True),
        receipts=[receipt],
        cloud_phase_b_enabled=True,
    )
    alert_md = publish_ws.render_publish_alert_issue_markdown(
        gate_report=_sample_gate_report(allow=True),
        receipts=[receipt],
        cloud_phase_b_enabled=True,
    )

    for surface in (step_md, pr_md, alert_md):
        assert "\r" not in surface
        assert "<script>" not in surface
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in surface
        assert "'backticks'" in surface
        assert "\\|" in surface
        assert "\\[link\\](x)" in surface
        assert "[link](x)" not in surface
        probe_lines = [
            line for line in surface.splitlines() if "Smoke Probe" in line or "smoke_probe=" in line
        ]
        assert len(probe_lines) == 1
        assert "newline" in probe_lines[0]

    # Verify explicit 160-char status cap and 240-char detail cap via forged model_construct
    forged_probe = SmokeProbeResult.model_construct(
        publishedfileid=3400000001,
        status=cast(object, "S" * 220),
        verified=False,
        strict=False,
        pre_time_updated=None,
        post_time_updated=None,
        attempts=1,
        http_status=500,
        steam_result=None,
        detail="D" * 350,
    )
    forged_receipt = SteamCmdPublishReceipt.model_construct(
        schema_version=1,
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3400000001,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        auth_failure_reason=None,
        error_summary=None,
        payload_sha256="a" * 64,
        package_version="1.62-2026.51",
        diagnostics=[],
        smoke_probe=forged_probe,
    )
    forged_step = render_publish_receipt_step_summary_markdown(forged_receipt)
    assert ("S" * 160) in forged_step
    assert ("S" * 161) not in forged_step
    assert ("D" * 240) in forged_step
    assert ("D" * 241) not in forged_step
