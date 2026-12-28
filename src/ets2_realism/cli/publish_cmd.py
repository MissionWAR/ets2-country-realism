"""CLI commands for Phase A release orchestration and Phase B Workshop publishing primitives."""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import zipfile
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.cli._common import (
    _emit_text_output,
    _make_help_handler,
    _parse_iso_date_arg,
    _SubparsersRegistrar,
    add_author_arg,
    add_baseline_dir_arg,
    add_json_arg,
    add_prices_lock_arg,
    add_registry_path_args,
)
from ets2_realism.merge import build_promods_edition
from ets2_realism.publish import (
    DEFAULT_ALERT_ISSUE_MAX_CHARS,
    DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS,
    DEFAULT_MAX_CORE_FALLBACKS,
    DEFAULT_PHASE_A_BRANCH,
    DEFAULT_PROMODS_STATE_PATH,
    DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS,
    DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
    DEFAULT_UPLOAD_TIMEOUT_SECONDS,
    GATE_EXIT_ERROR,
    AnomalyGateReport,
    LedgerFinalizationResult,
    LocalSyncScope,
    LocalSyncTarget,
    PhaseAReleaseSummary,
    ProModsBuildOutput,
    PublishedEditionState,
    StagingLayout,
    SteamAuthMode,
    SteamCmdCredentials,
    evaluate_publish_anomaly_gate_from_paths,
    finalize_published_ledger,
    load_fetch_summary_json,
    load_publish_receipt,
    load_published_ledger,
    load_release_summary_json,
    prepare_steamcmd_upload,
    query_published_file_details,
    render_fetch_step_summary_markdown,
    render_gate_report_text,
    render_local_sync_summary_text,
    render_publish_alert_issue_markdown,
    render_publish_receipt_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
    render_smoke_probe_result_text,
    resolve_steamcmd_executable,
    run_local_workshop_sync,
    run_phase_a_release,
    run_post_upload_smoke_probe,
    run_steamcmd_publish,
    serialize_finalization_result_bytes,
    serialize_gate_report_bytes,
    serialize_local_sync_summary_bytes,
    serialize_receipt_bytes,
    serialize_smoke_probe_result_bytes,
    write_publish_receipt,
)
from ets2_realism.registry import (
    RealismSnapshot,
    Season,
    load_realism_snapshot,
)
from ets2_realism.validate.models import PackageProfile
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError


def _handle_publish_release(args: argparse.Namespace) -> int:
    state_path = cast(Path, args.state)
    prices_lock_path = cast(Path | None, args.prices_lock)
    out_dir = cast(Path, args.out_dir)
    changelogs_dir = cast(Path, args.changelogs_dir)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    icons_dir = cast(Path | None, args.icons_dir)
    raw_build_date = cast(str | None, args.build_date)
    author = cast(str, args.author)
    anchor_year = cast(int | None, args.anchor_year)
    write_state = cast(bool, args.write_state)
    force_run = cast(bool, args.force)
    previous_snapshots_dir = cast(Path | None, args.previous_snapshots_dir)
    as_json = cast(bool, args.json)

    try:
        parsed_build_date = _parse_iso_date_arg(raw_build_date, flag_name="--build-date")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    try:
        previous_snapshots: dict[Season, RealismSnapshot] | None = None
        if previous_snapshots_dir is not None:
            if not previous_snapshots_dir.is_dir():
                raise FileNotFoundError(
                    f"--previous-snapshots-dir does not exist or is not a directory: "
                    f"{previous_snapshots_dir}"
                )
            loaded_prev: dict[Season, RealismSnapshot] = {}
            for edition_name in ("summer", "winter"):
                snap_file = previous_snapshots_dir / f"realism-snapshot-{edition_name}.json"
                if snap_file.is_file():
                    loaded_prev[edition_name] = load_realism_snapshot(snap_file)
            if loaded_prev:
                previous_snapshots = loaded_prev

        summary = run_phase_a_release(
            state_path=state_path,
            prices_lock_path=prices_lock_path,
            out_dir=out_dir,
            changelogs_dir=changelogs_dir,
            laws_dir=laws_dir,
            mappings_path=mappings_path,
            baseline_dir=baseline_dir,
            icons_dir=icons_dir,
            build_date=parsed_build_date,
            author=author,
            anchor_year=anchor_year,
            write_state=write_state,
            force_run=force_run,
            previous_snapshots=previous_snapshots,
        )
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: Phase A release failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = summary.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    changed_label = ", ".join(summary.changed_editions) if summary.changed_editions else "none"
    print(
        f"Phase A release complete ({summary.build_date}): "
        f"any_changed={str(summary.any_changed).lower()}, "
        f"snapshots_changed={str(summary.snapshots_changed).lower()}, "
        f"changed_editions=[{changed_label}], "
        f"force_run={str(summary.force_run).lower()}"
    )
    for edition in ("summer", "winter"):
        res = summary.editions[edition]
        status = "CHANGED" if res.changed else "NO-OP"
        print(
            f"  {edition}: {status} version={res.package_version} "
            f"payload_sha256={res.payload_sha256[:12]}... "
            f"snapshot_sha256={res.snapshot_sha256[:12]}..."
        )
    return 0


def _read_utf8_no_bom(path: Path, *, label: str) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"{label} does not exist: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label} must not contain a UTF-8 BOM: {path}")
    return raw.decode("utf-8")


def _parse_optional_positive_int_env(var_name: str) -> int | None:
    raw = os.environ.get(var_name, "").strip()
    if not raw:
        return None
    if not raw.isascii() or not raw.isdigit():
        raise ValueError(f"Environment variable {var_name} must be a positive integer")
    parsed = int(raw)
    if parsed <= 0:
        raise ValueError(f"Environment variable {var_name} must be > 0")
    return parsed


def _handle_publish_format_summary(args: argparse.Namespace) -> int:
    mode = cast(str, args.mode)
    fetch_summary_path = cast(Path, args.fetch_summary)
    release_summary_path = cast(Path, args.release_summary)
    receipt_paths = cast(list[Path] | None, args.receipt)
    gate_report_path = cast(Path | None, args.gate_report)
    finalization_report_path = cast(Path | None, args.finalization_report)
    cloud_phase_b = cast(bool, args.cloud_phase_b)
    summer_job_result = cast(str | None, args.summer_job_result)
    winter_job_result = cast(str | None, args.winter_job_result)
    run_url = cast(str | None, args.run_url)
    max_chars = cast(int, args.max_chars)
    out_path = cast(Path | None, args.out)
    append = cast(bool, args.append)

    if append and out_path is None:
        print("error: --append requires --out", file=sys.stderr)
        return 1

    try:
        gate_report = (
            AnomalyGateReport.model_validate_json(
                _read_utf8_no_bom(gate_report_path, label="Gate report")
            )
            if gate_report_path is not None
            else None
        )
        finalization_result = (
            LedgerFinalizationResult.model_validate_json(
                _read_utf8_no_bom(finalization_report_path, label="Finalization report")
            )
            if finalization_report_path is not None
            else None
        )

        if mode == "step-summary":
            fetch_data = load_fetch_summary_json(fetch_summary_path)
            rendered = render_fetch_step_summary_markdown(fetch_data)
        elif mode == "pr-body":
            if not fetch_summary_path.exists() and not fetch_summary_path.is_symlink():
                fetch_data_opt = None
            else:
                fetch_data_opt = load_fetch_summary_json(fetch_summary_path)
            loaded_receipts = [load_publish_receipt(path) for path in (receipt_paths or [])]
            has_phase_b_flags = (
                gate_report is not None
                or finalization_result is not None
                or bool(loaded_receipts)
                or cloud_phase_b
                or summer_job_result is not None
                or winter_job_result is not None
                or run_url is not None
            )
            if has_phase_b_flags:
                rendered = render_release_pr_body_markdown(
                    fetch_data_opt,
                    gate_report=gate_report,
                    finalization_result=finalization_result,
                    receipts=loaded_receipts,
                    cloud_phase_b_enabled=cloud_phase_b,
                    summer_job_result=summer_job_result,
                    winter_job_result=winter_job_result,
                    run_url=run_url,
                    max_chars=max_chars,
                )
            else:
                rendered = render_release_pr_body_markdown(
                    fetch_data_opt,
                    max_chars=max_chars,
                )
        elif mode == "github-output":
            summary = PhaseAReleaseSummary.model_validate_json(
                release_summary_path.read_text("utf-8")
            )
            rendered = render_release_github_outputs(summary)
        elif mode == "receipt-summary":
            effective_paths = (
                receipt_paths
                if receipt_paths is not None
                else [Path("dist/receipts/workshop-spike-receipt.json")]
            )
            if len(effective_paths) != 1:
                raise ValueError("--mode receipt-summary accepts at most one --receipt path")
            receipt = load_publish_receipt(effective_paths[0])
            rendered = render_publish_receipt_step_summary_markdown(receipt)
        elif mode == "alert-issue":
            loaded_receipts = [load_publish_receipt(path) for path in (receipt_paths or [])]
            rendered = render_publish_alert_issue_markdown(
                gate_report=gate_report,
                receipts=loaded_receipts,
                finalization_result=finalization_result,
                summer_job_result=summer_job_result,
                winter_job_result=winter_job_result,
                run_url=run_url,
                cloud_phase_b_enabled=cloud_phase_b,
                max_chars=max_chars,
            )
        else:
            raise ValueError(f"Unsupported publish format-summary mode: {mode!r}")

        _emit_text_output(rendered, out_path=out_path, append=append)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish format-summary failed: {exc}", file=sys.stderr)
        return 1

    return 0


def _handle_publish_gate(args: argparse.Namespace) -> int:
    fetch_summary_path = cast(Path, args.fetch_summary)
    validation_report_paths = cast(list[Path] | None, args.validation_report) or []
    prices_lock_path = cast(Path | None, args.prices_lock)
    release_summary_path = cast(Path | None, args.release_summary)
    max_core_fallbacks = cast(int, args.max_core_fallbacks)
    allow_core_anomalies = cast(bool, args.allow_core_anomalies)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        report = evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=fetch_summary_path,
            validation_report_paths=validation_report_paths,
            prices_lock_path=prices_lock_path,
            release_summary_path=release_summary_path,
            max_core_fallbacks=max_core_fallbacks,
            allow_core_anomalies=allow_core_anomalies,
        )
        if as_json:
            rendered = serialize_gate_report_bytes(report).decode("utf-8")
        else:
            rendered = render_gate_report_text(report)
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish gate failed: {exc}", file=sys.stderr)
        return GATE_EXIT_ERROR

    return report.exit_code


def _read_steamcmd_credentials_from_env(auth_mode: SteamAuthMode) -> SteamCmdCredentials:
    """Read SteamCMD credentials strictly from environment variables (zero CLI argv flags)."""
    username = os.environ.get("STEAM_USERNAME", "").strip()
    if not username:
        raise ValueError("Missing required environment variable: STEAM_USERNAME")

    if auth_mode == "totp":
        password = os.environ.get("STEAM_PASSWORD", "")
        if not password.strip():
            raise ValueError("Missing required environment variable: STEAM_PASSWORD")
        shared_secret_b64 = os.environ.get("STEAM_SHARED_SECRET", "").strip()
        if not shared_secret_b64:
            raise ValueError("Missing required environment variable: STEAM_SHARED_SECRET")
        return SteamCmdCredentials(
            username=username,
            password=password,
            shared_secret_b64=shared_secret_b64,
        )

    if auth_mode == "cached_login":
        return SteamCmdCredentials(username=username)

    config_vdf_b64 = os.environ.get("STEAM_CONFIG_VDF", "").strip()
    if not config_vdf_b64:
        raise ValueError("Missing required environment variable: STEAM_CONFIG_VDF")
    return SteamCmdCredentials(
        username=username,
        config_vdf_b64=config_vdf_b64,
    )


def _handle_publish_steamcmd_prep(args: argparse.Namespace) -> int:
    edition = cast(Season, args.edition)
    profile = cast(PackageProfile, args.profile)
    publishedfileid = cast(int, args.publishedfileid)
    source_dir = cast(Path, args.source_dir)
    staging_dir = cast(Path, args.staging_dir)
    vdf_out = cast(Path, args.vdf_out)
    changelog_path = cast(Path, args.changelog)
    layout = cast(StagingLayout, args.layout)
    baseline_dir = cast(Path | None, args.baseline_dir)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        raw_changelog = changelog_path.read_bytes()
        if raw_changelog.startswith(b"\xef\xbb\xbf"):
            raise ValueError(f"Changelog must be UTF-8 without BOM: {changelog_path}")
        changenote_markdown = raw_changelog.decode("utf-8")

        prepared = prepare_steamcmd_upload(
            edition=edition,
            publishedfileid=publishedfileid,
            source_workshop_dir=source_dir,
            staging_dir=staging_dir,
            vdf_path=vdf_out,
            changenote_markdown=changenote_markdown,
            layout=layout,
            baseline_dir=baseline_dir,
            profile=profile,
        )
        if as_json:
            payload: object = prepared.model_dump(mode="json")
            rendered = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        else:
            rendered = (
                f"Prepared SteamCMD upload ({prepared.edition}): "
                f"profile={prepared.profile}, "
                f"publishedfileid={prepared.publishedfileid}, "
                f"layout={prepared.layout}, "
                f"staged_files={prepared.staged_file_count}, "
                f"changenote_bytes={prepared.changenote_bytes}, "
                f"vdf={prepared.vdf_path}\n"
            )
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish steamcmd-prep failed: {exc}", file=sys.stderr)
        return 1

    return 0


def _resolve_smoke_probe_flags(
    raw_smoke_probe: bool | None,
    strict_smoke_probe: bool,
    *,
    default_enabled: bool,
) -> tuple[bool, bool]:
    """Resolve tri-state ``--smoke-probe`` / ``--no-smoke-probe`` + ``--strict-smoke-probe``."""
    if raw_smoke_probe is False and strict_smoke_probe:
        raise ValueError("--no-smoke-probe cannot be combined with --strict-smoke-probe")
    if strict_smoke_probe:
        return True, True
    if raw_smoke_probe is None:
        return default_enabled, False
    return raw_smoke_probe, False


def _handle_publish_smoke_probe(args: argparse.Namespace) -> int:
    publishedfileid = cast(int, args.publishedfileid)
    pre_time_updated = cast(int | None, args.pre_time_updated)
    max_attempts = cast(int, args.max_attempts)
    timeout = cast(float, args.timeout)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        if isinstance(publishedfileid, bool) or publishedfileid <= 0:
            raise ValueError(
                f"--publishedfileid must be a positive integer, got {publishedfileid!r}"
            )
        if isinstance(max_attempts, bool) or max_attempts <= 0:
            raise ValueError(f"--max-attempts must be a positive integer, got {max_attempts!r}")
        if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0.0:
            raise ValueError(f"--timeout must be a positive finite number, got {timeout!r}")
        if pre_time_updated is not None and (
            isinstance(pre_time_updated, bool) or pre_time_updated < 0
        ):
            raise ValueError(
                f"--pre-time-updated must be a non-negative integer, got {pre_time_updated!r}"
            )

        if pre_time_updated is None:
            result = query_published_file_details(
                publishedfileid,
                timeout_seconds=timeout,
            )
        else:
            result = run_post_upload_smoke_probe(
                publishedfileid,
                pre_time_updated=pre_time_updated,
                max_attempts=max_attempts,
                timeout_seconds=timeout,
            )

        if as_json:
            rendered = serialize_smoke_probe_result_bytes(result).decode("utf-8")
        else:
            rendered = render_smoke_probe_result_text(result)
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish smoke-probe failed: {exc}", file=sys.stderr)
        return 1

    return 0 if result.verified else 1


def _handle_publish_steamcmd_run(args: argparse.Namespace) -> int:
    steamcmd_executable = cast(Path, args.steamcmd)
    vdf_path = cast(Path, args.vdf)
    edition = cast(Season, args.edition)
    publishedfileid = cast(int, args.publishedfileid)
    auth_mode = cast(SteamAuthMode, args.auth_mode)
    layout = cast(StagingLayout, args.layout)
    receipt_out = cast(Path, args.receipt_out)
    temp_root = cast(Path | None, args.temp_root)
    release_summary_path = cast(Path | None, args.release_summary)
    payload_sha256 = cast(str | None, args.payload_sha256)
    package_version = cast(str | None, args.package_version)
    bootstrap_timeout = cast(float, args.bootstrap_timeout)
    upload_timeout = cast(float, args.upload_timeout)
    raw_smoke_probe = cast(bool | None, args.smoke_probe)
    raw_strict_smoke_probe = cast(bool, args.strict_smoke_probe)
    as_json = cast(bool, args.json)

    try:
        smoke_probe_enabled, strict_smoke_probe = _resolve_smoke_probe_flags(
            raw_smoke_probe,
            raw_strict_smoke_probe,
            default_enabled=False,
        )

        in_github_actions = os.environ.get("GITHUB_ACTIONS", "").strip().lower() == "true"
        if in_github_actions and as_json and auth_mode == "totp":
            raise ValueError(
                "--json cannot be combined with GITHUB_ACTIONS=true in totp mode "
                "(read machine-readable JSON from --receipt-out so stdout preserves ::add-mask::)"
            )

        if release_summary_path is not None:
            release_summary = load_release_summary_json(release_summary_path)
            edition_res = release_summary.editions.get(edition)
            if edition_res is None:
                raise ValueError(f"Release summary is missing edition {edition!r}")
            if payload_sha256 is None:
                payload_sha256 = edition_res.payload_sha256
            if package_version is None:
                package_version = edition_res.package_version

        credentials = _read_steamcmd_credentials_from_env(auth_mode)

        on_dynamic_secret: Callable[[str], None] | None = None
        if in_github_actions:

            def _mask_github_secret(code: str) -> None:
                sys.stdout.write(f"::add-mask::{code}\n")
                sys.stdout.flush()

            on_dynamic_secret = _mask_github_secret

        resolved_steamcmd = (
            resolve_steamcmd_executable(steamcmd_executable)
            if auth_mode == "cached_login"
            else steamcmd_executable
        )
        working_dir = resolved_steamcmd.parent if auth_mode == "cached_login" else None
        receipt = run_steamcmd_publish(
            steamcmd_executable=resolved_steamcmd,
            vdf_path=vdf_path,
            edition=edition,
            publishedfileid=publishedfileid,
            auth_mode=auth_mode,
            credentials=credentials,
            layout=layout,
            temp_root=temp_root,
            working_dir=working_dir,
            payload_sha256=payload_sha256,
            package_version=package_version,
            bootstrap_timeout_seconds=bootstrap_timeout,
            upload_timeout_seconds=upload_timeout,
            smoke_probe=smoke_probe_enabled,
            strict_smoke_probe=strict_smoke_probe,
            on_dynamic_secret=on_dynamic_secret,
            runner=subprocess.run,
            clock=time.time,
            sleeper=time.sleep,
        )
        write_publish_receipt(receipt, receipt_out)

        if as_json:
            sys.stdout.write(serialize_receipt_bytes(receipt).decode("utf-8"))
        else:
            status = "PASS" if receipt.ok else "FAILED"
            reason_suffix = (
                f", auth_failure_reason={receipt.auth_failure_reason}"
                if receipt.auth_failure_reason is not None
                else ""
            )
            smoke_probe_suffix = (
                f", smoke_probe={receipt.smoke_probe.status}"
                if receipt.smoke_probe is not None
                else ""
            )
            print(
                f"SteamCMD publish {status}: edition={receipt.edition}, "
                f"publishedfileid={receipt.publishedfileid}, "
                f"auth_mode={receipt.auth_mode}, "
                f"exit_code={receipt.exit_code}{reason_suffix}{smoke_probe_suffix}, "
                f"receipt={receipt_out}"
            )
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish steamcmd-run failed: {exc}", file=sys.stderr)
        return 1

    return 0 if receipt.ok else 1


def _handle_publish_finalize_ledger(args: argparse.Namespace) -> int:
    state_path = cast(Path, args.state)
    release_summary_path = cast(Path, args.release_summary)
    receipt_paths = cast(list[Path] | None, args.receipt) or []
    write_state = cast(bool, args.write_state)
    phase_a_handoff = cast(bool, args.phase_a_handoff)
    changelogs_in_dir = cast(Path | None, args.changelogs_in_dir)
    changelogs_out_dir = cast(Path | None, args.changelogs_out_dir)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        existing_ledger = load_published_ledger(state_path)
        summary = load_release_summary_json(release_summary_path)
        loaded_receipts = [load_publish_receipt(path) for path in receipt_paths]

        candidate_states: dict[Season, PublishedEditionState | None] = {
            edition: res.candidate_state for edition, res in summary.editions.items()
        }
        snapshot_changed_editions: list[Season] = [
            edition for edition, res in summary.editions.items() if res.snapshot_changed
        ]

        result = finalize_published_ledger(
            existing_ledger,
            candidate_states,
            loaded_receipts,
            changed_editions=summary.changed_editions,
            snapshot_changed_editions=snapshot_changed_editions,
            state_path=state_path,
            write_state=write_state,
            changelogs_in_dir=changelogs_in_dir,
            changelogs_out_dir=changelogs_out_dir,
            promote_candidates_without_receipts=phase_a_handoff,
        )

        if as_json:
            rendered = serialize_finalization_result_bytes(result).decode("utf-8")
        else:
            advanced = ", ".join(result.advanced_editions) or "none"
            snap_only = ", ".join(result.snapshot_only_advanced_editions) or "none"
            retained = ", ".join(result.retained_editions) or "none"
            failed = ", ".join(result.failed_editions) or "none"
            rendered = (
                f"Ledger finalization complete: "
                f"ledger_changed={str(result.ledger_changed).lower()}, "
                f"wrote_ledger={str(result.wrote_ledger).lower()}, "
                f"advanced=[{advanced}], "
                f"snapshot_only=[{snap_only}], "
                f"retained=[{retained}], "
                f"failed=[{failed}]\n"
            )
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish finalize-ledger failed: {exc}", file=sys.stderr)
        return 1

    return 0


def _resolve_sync_scope(
    raw_sync_scope: LocalSyncScope | None,
    *,
    include_promods: bool,
    promods_only: bool,
) -> LocalSyncScope:
    """Resolve ``--sync-scope`` plus ``--include-promods`` / ``--promods-only`` aliases."""
    if include_promods and promods_only:
        raise ValueError("--include-promods cannot be combined with --promods-only")
    if raw_sync_scope == "core" and (include_promods or promods_only):
        conflict_flag = "--include-promods" if include_promods else "--promods-only"
        raise ValueError(f"--sync-scope core cannot be combined with {conflict_flag}")
    if raw_sync_scope == "all" and promods_only:
        raise ValueError("--sync-scope all cannot be combined with --promods-only")
    if raw_sync_scope == "promods" and include_promods:
        raise ValueError("--sync-scope promods cannot be combined with --include-promods")
    if promods_only:
        return "promods"
    if include_promods:
        return "all"
    if raw_sync_scope is not None:
        return raw_sync_scope
    return "core"


def _build_promods_for_local_sync(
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
    """Top-of-DAG CLI DI adapter wrapping ``merge.build_promods_edition`` for ``publish/``."""
    report = build_promods_edition(
        edition,
        out_dir,
        mod_dir=mod_dir,
        snapshot_path=snapshot_path,
        checksums_path=checksums_path,
        require_all_packs=require_all_packs,
        baseline_dir=baseline_dir,
        package_version=package_version,
    )
    if not report.validation_ok:
        raise ValueError(
            f"ProMods {edition} edition build failed offline validation (validation_ok=False)"
        )
    return ProModsBuildOutput(
        edition=report.edition,
        package_version=report.package_version,
        packs_discovered=list(report.packs_discovered),
        countries_patched=report.countries_patched,
        vanilla_countries_emitted=report.vanilla_countries_emitted,
        promods_countries_emitted=report.promods_countries_emitted,
        pm_fuel_modules_emitted=list(report.pm_fuel_modules_emitted),
        workshop_dir=report.workshop_dir,
        workshop_file_count=report.workshop_file_count,
        validation_ok=True,
    )


def _handle_publish_local_sync(args: argparse.Namespace) -> int:
    bundle_dir = cast(Path | None, args.bundle_dir)
    branch = cast(str, args.branch)
    steamcmd_executable = cast(Path | None, args.steamcmd)
    raw_username = cast(str | None, args.steam_username)
    summer_item_id = cast(int | None, args.summer_item_id)
    winter_item_id = cast(int | None, args.winter_item_id)
    raw_sync_scope = cast(LocalSyncScope | None, args.sync_scope)
    include_promods = cast(bool, args.include_promods)
    promods_only = cast(bool, args.promods_only)
    promods_summer_item_id = cast(int | None, args.promods_summer_item_id)
    promods_winter_item_id = cast(int | None, args.promods_winter_item_id)
    mod_dir = cast(Path | None, args.mod_dir)
    snapshots_dir = cast(Path | None, args.snapshots_dir)
    promods_state_path = cast(Path, args.promods_state)
    allow_partial_packs = cast(bool, args.allow_partial_packs)
    target_edition = cast(LocalSyncTarget, args.target_edition)
    layout = cast(StagingLayout, args.layout)
    state_path = cast(Path, args.state)
    prices_lock_out_path = cast(Path, args.prices_lock)
    changelogs_out_dir = cast(Path, args.changelogs_out_dir)
    receipts_dir = cast(Path | None, args.receipts_dir)
    baseline_dir = cast(Path | None, args.baseline_dir)
    allow_core_anomalies = cast(bool, args.allow_core_anomalies)
    force = cast(bool, args.force)
    dry_run = cast(bool, args.dry_run)
    git_commit = cast(bool, args.git_commit)
    git_push = cast(bool, args.git_push)
    raw_smoke_probe = cast(bool | None, args.smoke_probe)
    raw_strict_smoke_probe = cast(bool, args.strict_smoke_probe)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        sync_scope = _resolve_sync_scope(
            raw_sync_scope,
            include_promods=include_promods,
            promods_only=promods_only,
        )
        smoke_probe_enabled, strict_smoke_probe = _resolve_smoke_probe_flags(
            raw_smoke_probe,
            raw_strict_smoke_probe,
            default_enabled=True,
        )
        promods_enabled = sync_scope in {"promods", "all"}

        resolved_username = (
            raw_username.strip()
            if raw_username is not None and raw_username.strip()
            else os.environ.get("STEAM_USERNAME", "").strip() or None
        )
        resolved_summer_id = (
            summer_item_id
            if summer_item_id is not None
            else _parse_optional_positive_int_env("STEAM_SUMMER_ITEM_ID")
        )
        resolved_winter_id = (
            winter_item_id
            if winter_item_id is not None
            else _parse_optional_positive_int_env("STEAM_WINTER_ITEM_ID")
        )
        resolved_promods_summer_id = (
            promods_summer_item_id
            if promods_summer_item_id is not None
            else (
                _parse_optional_positive_int_env("STEAM_PROMODS_SUMMER_ITEM_ID")
                if promods_enabled
                else None
            )
        )
        resolved_promods_winter_id = (
            promods_winter_item_id
            if promods_winter_item_id is not None
            else (
                _parse_optional_positive_int_env("STEAM_PROMODS_WINTER_ITEM_ID")
                if promods_enabled
                else None
            )
        )
        env_mod_dir = os.environ.get("ETS2_MOD_DIR", "").strip() if promods_enabled else ""
        resolved_mod_dir = (
            mod_dir if mod_dir is not None else (Path(env_mod_dir) if env_mod_dir else None)
        )

        summary = run_local_workshop_sync(
            steamcmd_executable=steamcmd_executable,
            steam_username=resolved_username,
            summer_item_id=resolved_summer_id,
            winter_item_id=resolved_winter_id,
            promods_summer_item_id=resolved_promods_summer_id,
            promods_winter_item_id=resolved_promods_winter_id,
            sync_scope=sync_scope,
            bundle_dir=bundle_dir,
            branch=branch,
            target_edition=target_edition,
            layout=layout,
            state_path=state_path,
            promods_state_path=promods_state_path,
            prices_lock_out_path=prices_lock_out_path,
            changelogs_out_dir=changelogs_out_dir,
            receipts_dir=receipts_dir,
            baseline_dir=baseline_dir,
            mod_dir=resolved_mod_dir,
            snapshots_dir=snapshots_dir,
            allow_core_anomalies=allow_core_anomalies,
            allow_partial_packs=allow_partial_packs,
            force=force,
            dry_run=dry_run,
            git_commit=git_commit,
            git_push=git_push,
            smoke_probe=smoke_probe_enabled,
            strict_smoke_probe=strict_smoke_probe,
            promods_builder=_build_promods_for_local_sync if promods_enabled else None,
            runner=subprocess.run,
        )
        if as_json:
            rendered = serialize_local_sync_summary_bytes(summary).decode("utf-8")
        else:
            rendered = render_local_sync_summary_text(summary)
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
        zlib.error,
        zipfile.BadZipFile,
    ) as exc:
        print(f"error: publish local-sync failed: {exc}", file=sys.stderr)
        return 1

    return summary.exit_code


def register_publish_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``publish`` subcommand group."""
    publish_parser = subparsers.add_parser(
        "publish",
        help="Run Phase A diff-gated release orchestration and Phase B Workshop publishing tools.",
    )
    publish_parser.set_defaults(handler=_make_help_handler(publish_parser))
    publish_subparsers = publish_parser.add_subparsers(
        dest="publish_command",
        metavar="SUBCOMMAND",
    )

    publish_release = publish_subparsers.add_parser(
        "release",
        help="Build, offline-validate, diff-gate, and emit Phase A seasonal Core releases.",
    )
    publish_release.add_argument(
        "--state",
        type=Path,
        default=Path("state/published.json"),
        help="Path to the v1 published release ledger (default: state/published.json).",
    )
    add_prices_lock_arg(
        publish_release,
        help_text="Path to canonical state/prices.lock.json lockfile (default: bundled).",
    )
    publish_release.add_argument(
        "--out-dir",
        type=Path,
        default=Path("dist"),
        help="Output directory for workshop/, local/, snapshots/, and release_summary.json.",
    )
    publish_release.add_argument(
        "--changelogs-dir",
        type=Path,
        default=Path("."),
        help="Output directory for CHANGELOG_SUMMER.md and CHANGELOG_WINTER.md (default: .).",
    )
    add_registry_path_args(publish_release)
    publish_release.add_argument(
        "--icons-dir",
        type=Path,
        default=None,
        help="Directory containing checked-in summer.jpg and winter.jpg icons (default: bundled).",
    )
    publish_release.add_argument(
        "--build-date",
        type=str,
        default=None,
        help="Optional ISO YYYY-MM-DD date used for ISO-week package_version resolution.",
    )
    add_author_arg(publish_release)
    publish_release.add_argument(
        "--anchor-year",
        type=int,
        default=None,
        help="Anchor year for seasonal DST resolution (default: build date year).",
    )
    publish_release.add_argument(
        "--write-state",
        action="store_true",
        help="Update --state published ledger file when one or more editions changed.",
    )
    publish_release.add_argument(
        "--force",
        action="store_true",
        help="Emit validated changelogs and artifacts even when canonical hashes are unchanged.",
    )
    publish_release.add_argument(
        "--previous-snapshots-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory containing previous realism-snapshot-{summer,winter}.json "
            "files for structured changelog diffing."
        ),
    )
    add_json_arg(publish_release, "Print PhaseAReleaseSummary as JSON.")
    publish_release.set_defaults(handler=_handle_publish_release)

    publish_format_summary = publish_subparsers.add_parser(
        "format-summary",
        help=(
            "Format sanitized GitHub Actions step summary, PR body, alert issue, "
            "or GITHUB_OUTPUT lines."
        ),
    )
    publish_format_summary.add_argument(
        "--mode",
        choices=("step-summary", "pr-body", "github-output", "receipt-summary", "alert-issue"),
        required=True,
        help="Output mode: step-summary, pr-body, github-output, receipt-summary, or alert-issue.",
    )
    publish_format_summary.add_argument(
        "--fetch-summary",
        type=Path,
        default=Path("dist/fetch_summary.json"),
        help="Path to dist/fetch_summary.json (default: dist/fetch_summary.json).",
    )
    publish_format_summary.add_argument(
        "--release-summary",
        type=Path,
        default=Path("dist/release_summary.json"),
        help="Path to dist/release_summary.json (default: dist/release_summary.json).",
    )
    publish_format_summary.add_argument(
        "--receipt",
        type=Path,
        action="append",
        default=None,
        help=(
            "Repeatable path to SteamCmdPublishReceipt JSON for receipt-summary, pr-body, "
            "or alert-issue (receipt-summary defaults to "
            "dist/receipts/workshop-spike-receipt.json)."
        ),
    )
    publish_format_summary.add_argument(
        "--gate-report",
        type=Path,
        default=None,
        help="Optional path to AnomalyGateReport JSON for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--finalization-report",
        type=Path,
        default=None,
        help="Optional path to LedgerFinalizationResult JSON for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--cloud-phase-b",
        action="store_true",
        help="Indicate Cloud Phase B publishing was enabled for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--summer-job-result",
        type=str,
        default=None,
        help="Optional publish-workshop-summer job status string for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--winter-job-result",
        type=str,
        default=None,
        help="Optional publish-workshop-winter job status string for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--run-url",
        type=str,
        default=None,
        help="Optional GitHub Actions workflow run URL for pr-body or alert-issue modes.",
    )
    publish_format_summary.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_ALERT_ISSUE_MAX_CHARS,
        help=(
            "Maximum character length for --mode pr-body or alert-issue output "
            f"(default: {DEFAULT_ALERT_ISSUE_MAX_CHARS})."
        ),
    )
    publish_format_summary.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output file path (writes to stdout when omitted).",
    )
    publish_format_summary.add_argument(
        "--append",
        action="store_true",
        help="Append to --out preserving file inode (requires --out).",
    )
    publish_format_summary.set_defaults(handler=_handle_publish_format_summary)

    publish_gate = publish_subparsers.add_parser(
        "gate",
        help=(
            "Evaluate Core-vs-Extended fetch anomalies and Offline SCS Validator reports "
            "(exit 0=allow, 2=blocked, 1=error)."
        ),
    )
    publish_gate.add_argument(
        "--fetch-summary",
        type=Path,
        default=Path("dist/fetch_summary.json"),
        help="Path to dist/fetch_summary.json (default: dist/fetch_summary.json).",
    )
    publish_gate.add_argument(
        "--validation-report",
        type=Path,
        action="append",
        default=None,
        help="Repeatable path to Offline SCS ValidationReport JSON file.",
    )
    add_prices_lock_arg(
        publish_gate,
        help_text="Optional path to state/prices.lock.json for Core-36 fallback calibration.",
    )
    publish_gate.add_argument(
        "--release-summary",
        type=Path,
        default=None,
        help="Optional path to dist/release_summary.json for validation_ok cross-checking.",
    )
    publish_gate.add_argument(
        "--max-core-fallbacks",
        type=int,
        default=DEFAULT_MAX_CORE_FALLBACKS,
        help=(
            "Maximum allowed live Core-36 runtime fallbacks before blocking "
            f"(default: {DEFAULT_MAX_CORE_FALLBACKS})."
        ),
    )
    publish_gate.add_argument(
        "--allow-core-anomalies",
        action="store_true",
        help=(
            "Override Core fetch/price anomaly gate blocks ONLY (never bypasses Offline SCS "
            "Workshop Validator errors/warnings or license taint)."
        ),
    )
    publish_gate.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional atomic output file path (writes to stdout when omitted).",
    )
    add_json_arg(publish_gate, "Emit AnomalyGateReport as deterministic sorted JSON.")
    publish_gate.set_defaults(handler=_handle_publish_gate)

    publish_steamcmd_prep = publish_subparsers.add_parser(
        "steamcmd-prep",
        help="Stage, Offline-SCS-Validate, and write a strict 4-key SteamCMD update VDF.",
    )
    publish_steamcmd_prep.add_argument(
        "--edition",
        choices=("summer", "winter"),
        required=True,
        help="Seasonal edition to stage (summer or winter).",
    )
    publish_steamcmd_prep.add_argument(
        "--profile",
        choices=("core", "promods"),
        default="core",
        help="Offline SCS Workshop Validator profile: core (default) or promods.",
    )
    publish_steamcmd_prep.add_argument(
        "--publishedfileid",
        type=int,
        required=True,
        help="Target Steam Workshop PublishedFileID (positive integer; 0 is rejected).",
    )
    publish_steamcmd_prep.add_argument(
        "--source-dir",
        type=Path,
        required=True,
        help="Source Workshop directory containing versions.sii and universal/.",
    )
    publish_steamcmd_prep.add_argument(
        "--staging-dir",
        type=Path,
        required=True,
        help="Clean target staging directory to become VDF contentfolder.",
    )
    publish_steamcmd_prep.add_argument(
        "--vdf-out",
        type=Path,
        required=True,
        help="Output path for strict 4-key workshop.vdf (must lie strictly outside --staging-dir).",
    )
    publish_steamcmd_prep.add_argument(
        "--changelog",
        type=Path,
        required=True,
        help="UTF-8 no-BOM Markdown changelog file converted to <= 8,000-byte plain text.",
    )
    publish_steamcmd_prep.add_argument(
        "--layout",
        choices=("dir", "zip"),
        default="dir",
        help="Staged Workshop payload layout: dir (default) or zip (versions.sii + universal.zip).",
    )
    add_baseline_dir_arg(publish_steamcmd_prep)
    publish_steamcmd_prep.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional atomic output file path for prep summary/JSON (stdout when omitted).",
    )
    add_json_arg(publish_steamcmd_prep, "Emit PreparedSteamCmdUpload as deterministic sorted JSON.")
    publish_steamcmd_prep.set_defaults(handler=_handle_publish_steamcmd_prep)

    publish_steamcmd_run = publish_subparsers.add_parser(
        "steamcmd-run",
        help=(
            "Run sanitized SteamCMD Workshop upload using env-only credentials "
            "and write SteamCmdPublishReceipt JSON."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--steamcmd",
        type=Path,
        required=True,
        help="Path to native steamcmd executable (e.g., steamcmd.sh or steamcmd.exe).",
    )
    publish_steamcmd_run.add_argument(
        "--vdf",
        type=Path,
        required=True,
        help="Path to strict 4-key workshop.vdf produced by publish steamcmd-prep.",
    )
    publish_steamcmd_run.add_argument(
        "--edition",
        choices=("summer", "winter"),
        required=True,
        help="Seasonal Core edition being uploaded (summer or winter).",
    )
    publish_steamcmd_run.add_argument(
        "--publishedfileid",
        type=int,
        required=True,
        help="Expected target Steam Workshop PublishedFileID (positive integer).",
    )
    publish_steamcmd_run.add_argument(
        "--auth-mode",
        choices=("totp", "config_vdf", "cached_login"),
        default="totp",
        help=(
            "Auth mode: totp (default, STEAM_PASSWORD+STEAM_SHARED_SECRET), "
            "config_vdf, or cached_login (local native SteamCMD cache, STEAM_USERNAME only)."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--layout",
        choices=("dir", "zip"),
        default="dir",
        help="Staged Workshop payload layout recorded on the receipt: dir (default) or zip.",
    )
    publish_steamcmd_run.add_argument(
        "--receipt-out",
        type=Path,
        required=True,
        help="Output path for sanitized SteamCmdPublishReceipt JSON (written on pass and fail).",
    )
    publish_steamcmd_run.add_argument(
        "--temp-root",
        type=Path,
        default=None,
        help="Optional root directory for ephemeral 0600 runscript/config files.",
    )
    publish_steamcmd_run.add_argument(
        "--release-summary",
        type=Path,
        default=None,
        help=(
            "Optional PhaseAReleaseSummary JSON to auto-populate --payload-sha256 and "
            "--package-version when omitted."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--payload-sha256",
        type=str,
        default=None,
        help="Optional 64-hex canonical payload SHA-256 recorded on the receipt.",
    )
    publish_steamcmd_run.add_argument(
        "--package-version",
        type=str,
        default=None,
        help="Optional package_version recorded on the receipt.",
    )
    publish_steamcmd_run.add_argument(
        "--bootstrap-timeout",
        type=float,
        default=DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS,
        help=(
            "Timeout in seconds for steamcmd +quit self-update bootstrap "
            f"(default: {DEFAULT_BOOTSTRAP_TIMEOUT_SECONDS})."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--upload-timeout",
        type=float,
        default=DEFAULT_UPLOAD_TIMEOUT_SECONDS,
        help=(
            "Timeout in seconds for steamcmd +runscript upload "
            f"(default: {DEFAULT_UPLOAD_TIMEOUT_SECONDS})."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--smoke-probe",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "Run read-only Steam Web API post-upload smoke probe confirming time_updated "
            "advanced (default: disabled on steamcmd-run; pass --no-smoke-probe to explicitly "
            "disable)."
        ),
    )
    publish_steamcmd_run.add_argument(
        "--strict-smoke-probe",
        action="store_true",
        help=(
            "Hard-fail the publish receipt (ok=False, exit 1) if the post-upload smoke probe "
            "is not verified (implicitly enables --smoke-probe; incompatible with "
            "--no-smoke-probe)."
        ),
    )
    add_json_arg(publish_steamcmd_run, "Print sanitized SteamCmdPublishReceipt as JSON to stdout.")
    publish_steamcmd_run.set_defaults(handler=_handle_publish_steamcmd_run)

    publish_finalize_ledger = publish_subparsers.add_parser(
        "finalize-ledger",
        help=(
            "Selectively advance state/published.json and promote changelogs strictly for "
            "editions with confirmed ok=True SteamCMD receipts."
        ),
    )
    publish_finalize_ledger.add_argument(
        "--state",
        type=Path,
        default=Path("state/published.json"),
        help="Path to v1 published release ledger (default: state/published.json).",
    )
    publish_finalize_ledger.add_argument(
        "--release-summary",
        type=Path,
        default=Path("dist/release_summary.json"),
        help="Path to PhaseAReleaseSummary JSON (default: dist/release_summary.json).",
    )
    publish_finalize_ledger.add_argument(
        "--receipt",
        type=Path,
        action="append",
        default=None,
        help="Repeatable path to per-edition SteamCmdPublishReceipt JSON file.",
    )
    publish_finalize_ledger.add_argument(
        "--write-state",
        action="store_true",
        help="Atomically write updated --state ledger file when ledger_changed is True.",
    )
    publish_finalize_ledger.add_argument(
        "--phase-a-handoff",
        action="store_true",
        help=(
            "Promote candidate Phase A changed editions without SteamCMD receipts "
            "(cannot be combined with --receipt)."
        ),
    )
    publish_finalize_ledger.add_argument(
        "--changelogs-in-dir",
        type=Path,
        default=None,
        help=(
            "Optional input directory of candidate CHANGELOG_{SUMMER,WINTER}.md files "
            "(requires --changelogs-out-dir)."
        ),
    )
    publish_finalize_ledger.add_argument(
        "--changelogs-out-dir",
        type=Path,
        default=None,
        help=(
            "Optional destination directory for promoted CHANGELOG_{EDITION}.md files "
            "(requires --changelogs-in-dir)."
        ),
    )
    publish_finalize_ledger.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional atomic output file path for finalization summary/JSON (default: stdout).",
    )
    add_json_arg(
        publish_finalize_ledger,
        "Emit LedgerFinalizationResult as deterministic sorted JSON.",
    )
    publish_finalize_ledger.set_defaults(handler=_handle_publish_finalize_ledger)

    publish_local_sync = publish_subparsers.add_parser(
        "local-sync",
        help=(
            "Download or read a Phase A release bundle, validate/gate locally, upload via "
            "native SteamCMD cached_login, and selectively update the local release ledger."
        ),
    )
    publish_local_sync.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help=(
            "Optional local directory containing an extracted phase-a-release-bundle "
            "(downloads latest green workflow artifact via gh CLI when omitted)."
        ),
    )
    publish_local_sync.add_argument(
        "--branch",
        type=str,
        default=DEFAULT_PHASE_A_BRANCH,
        help=(
            "Git branch filter for gh run list when downloading the latest green bundle "
            f"(default: {DEFAULT_PHASE_A_BRANCH})."
        ),
    )
    publish_local_sync.add_argument(
        "--steamcmd",
        type=Path,
        default=None,
        help="Path to native local steamcmd executable (e.g., C:\\steamcmd\\steamcmd.exe).",
    )
    publish_local_sync.add_argument(
        "--steam-username",
        type=str,
        default=None,
        help="Steam account username for cached_login (falls back to STEAM_USERNAME env var).",
    )
    publish_local_sync.add_argument(
        "--summer-item-id",
        type=int,
        default=None,
        help="Summer Workshop PublishedFileID (falls back to STEAM_SUMMER_ITEM_ID env var).",
    )
    publish_local_sync.add_argument(
        "--winter-item-id",
        type=int,
        default=None,
        help="Winter Workshop PublishedFileID (falls back to STEAM_WINTER_ITEM_ID env var).",
    )
    publish_local_sync.add_argument(
        "--sync-scope",
        choices=("core", "promods", "all"),
        default=None,
        help=(
            "Edition sync scope: core (default), promods (standalone ProMods only), "
            "or all (Core + ProMods 4-edition sync)."
        ),
    )
    publish_local_sync.add_argument(
        "--include-promods",
        action="store_true",
        help="Convenience alias for --sync-scope all (syncs Core + ProMods editions).",
    )
    publish_local_sync.add_argument(
        "--promods-only",
        action="store_true",
        help="Convenience alias for --sync-scope promods (syncs ProMods editions only).",
    )
    publish_local_sync.add_argument(
        "--promods-summer-item-id",
        type=int,
        default=None,
        help=(
            "ProMods Summer Workshop PublishedFileID "
            "(falls back to STEAM_PROMODS_SUMMER_ITEM_ID env var when ProMods sync is enabled)."
        ),
    )
    publish_local_sync.add_argument(
        "--promods-winter-item-id",
        type=int,
        default=None,
        help=(
            "ProMods Winter Workshop PublishedFileID "
            "(falls back to STEAM_PROMODS_WINTER_ITEM_ID env var when ProMods sync is enabled)."
        ),
    )
    publish_local_sync.add_argument(
        "--mod-dir",
        type=Path,
        default=None,
        help=(
            "Directory containing local ProMods .scs archives "
            "(falls back to ETS2_MOD_DIR env var when ProMods sync is enabled)."
        ),
    )
    publish_local_sync.add_argument(
        "--snapshots-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory containing realism-snapshot-{summer,winter}.json and "
            "SHA256SUMS.txt for ProMods builds (overrides bundle dist/snapshots/)."
        ),
    )
    publish_local_sync.add_argument(
        "--promods-state",
        type=Path,
        default=DEFAULT_PROMODS_STATE_PATH,
        help=(
            "Gitignored local ProMods release ledger path "
            f"(default: {DEFAULT_PROMODS_STATE_PATH.as_posix()})."
        ),
    )
    publish_local_sync.add_argument(
        "--allow-partial-packs",
        action="store_true",
        help=(
            "Allow ProMods sync to proceed when fewer than all 4 ProMods packs "
            "(EU, TGS, ME, MA) are installed (unsafe default is require_all_packs=True)."
        ),
    )
    publish_local_sync.add_argument(
        "--target-edition",
        choices=("all", "summer", "winter"),
        default="all",
        help="Seasonal edition(s) to sync: all (default), summer, or winter.",
    )
    publish_local_sync.add_argument(
        "--layout",
        choices=("dir", "zip"),
        default="dir",
        help="Staged Workshop payload layout: dir (default) or zip.",
    )
    publish_local_sync.add_argument(
        "--state",
        type=Path,
        default=Path("state/published.json"),
        help="Local v1 published release ledger path (default: state/published.json).",
    )
    publish_local_sync.add_argument(
        "--prices-lock",
        type=Path,
        default=Path("state/prices.lock.json"),
        help=(
            "Local destination path for bundle prices.lock.json (default: state/prices.lock.json)."
        ),
    )
    publish_local_sync.add_argument(
        "--changelogs-out-dir",
        type=Path,
        default=Path("."),
        help="Destination directory for promoted CHANGELOG_{SUMMER,WINTER}.md (default: .).",
    )
    publish_local_sync.add_argument(
        "--receipts-dir",
        type=Path,
        default=None,
        help="Optional directory to write sanitized {summer,winter}-receipt.json files.",
    )
    add_baseline_dir_arg(publish_local_sync)
    publish_local_sync.add_argument(
        "--allow-core-anomalies",
        action="store_true",
        help=(
            "Override Core fetch/price anomaly gate blocks ONLY (never bypasses Offline SCS "
            "Workshop Validator errors/warnings or license taint)."
        ),
    )
    publish_local_sync.add_argument(
        "--force",
        action="store_true",
        help=(
            "Upload targeted editions even when local state/published.json SHA-256 already matches."
        ),
    )
    publish_local_sync.add_argument(
        "--dry-run",
        action="store_true",
        help="Run fresh validation, gate, and staging preview without uploading or writing state.",
    )
    publish_local_sync.add_argument(
        "--git-commit",
        action="store_true",
        help="Opt-in: stage allowlisted release files and create a local git commit.",
    )
    publish_local_sync.add_argument(
        "--git-push",
        action="store_true",
        help=(
            "Opt-in: run plain git push after --git-commit (never --force; requires --git-commit)."
        ),
    )
    publish_local_sync.add_argument(
        "--smoke-probe",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "Run read-only Steam Web API post-upload smoke probe confirming time_updated "
            "advanced after confirmed uploads (default: enabled warn-only on local-sync; "
            "pass --no-smoke-probe to disable)."
        ),
    )
    publish_local_sync.add_argument(
        "--strict-smoke-probe",
        action="store_true",
        help=(
            "Hard-fail each edition (exit 1, blocking ledger advancement) if its post-upload "
            "smoke probe is not verified (implicitly enables --smoke-probe; incompatible with "
            "--no-smoke-probe)."
        ),
    )
    publish_local_sync.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional atomic output file path for sync summary/JSON (default: stdout).",
    )
    add_json_arg(publish_local_sync, "Emit LocalSyncSummary as deterministic sorted JSON.")
    publish_local_sync.set_defaults(handler=_handle_publish_local_sync)

    publish_smoke_probe = publish_subparsers.add_parser(
        "smoke-probe",
        help=(
            "Run a read-only unauthenticated Steam Web API Workshop lookup or bounded "
            "post-upload time_updated confirmation probe (zero credentials required)."
        ),
    )
    publish_smoke_probe.add_argument(
        "--publishedfileid",
        type=int,
        required=True,
        help="Target Steam Workshop PublishedFileID to query (positive integer).",
    )
    publish_smoke_probe.add_argument(
        "--pre-time-updated",
        type=int,
        default=None,
        help=(
            "Optional pre-upload Unix epoch time_updated baseline; when supplied, polls with "
            "bounded backoff until post_time_updated > pre_time_updated."
        ),
    )
    publish_smoke_probe.add_argument(
        "--max-attempts",
        type=int,
        default=DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS,
        help=(
            "Maximum Steam Web API probe attempts when polling with --pre-time-updated "
            f"(default: {DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS})."
        ),
    )
    publish_smoke_probe.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
        help=(
            "Per-request HTTPS timeout in seconds for Steam Web API calls "
            f"(default: {DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS})."
        ),
    )
    publish_smoke_probe.add_argument(
        "--out",
        type=Path,
        default=None,
        help=(
            "Optional atomic output file path for probe summary or --json payload "
            "(default: stdout)."
        ),
    )
    add_json_arg(
        publish_smoke_probe,
        "Emit SmokeProbeResult as deterministic sorted JSON.",
    )
    publish_smoke_probe.set_defaults(handler=_handle_publish_smoke_probe)


__all__ = ["register_publish_parser"]
