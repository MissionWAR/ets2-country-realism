"""Unit and CLI tests for quarantined workflow summary helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

import ets2_realism.publish as publish_pkg
from ets2_realism.cli import main
from ets2_realism.cli._common import _emit_text_output
from ets2_realism.normalize.currencies import EXTENDED_GLOBAL_CURRENCIES
from ets2_realism.publish import (
    EditionReleaseResult,
    PhaseAReleaseSummary,
    render_fetch_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
)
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
        "render_fetch_step_summary_markdown",
        "render_release_github_outputs",
        "render_release_pr_body_markdown",
    }
    assert expected <= set(publish_pkg.__all__)
    assert publish_pkg.__all__ == sorted(publish_pkg.__all__)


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
