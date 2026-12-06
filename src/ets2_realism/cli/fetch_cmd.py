"""CLI command for live FX and fuel price fetching."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.cli._common import (
    _SubparsersRegistrar,
    add_baseline_dir_arg,
    add_json_arg,
)
from ets2_realism.fetch import (
    DEFAULT_FETCH_MAX_WORKERS,
    DEFAULT_TIMEOUT_SECONDS,
    MAX_FETCH_WORKERS,
    redact_url_secrets,
)


def _handle_fetch(args: argparse.Namespace) -> int:
    lock_path = cast(Path, args.lock_path)
    baseline_dir = cast(Path | None, args.baseline_dir)
    allow_jumps = cast(list[str] | None, args.allow_jump) or []
    fx_only = cast(bool, args.fx_only)
    seed_offline = cast(bool, args.seed_offline)
    no_global = cast(bool, args.no_global)
    no_tier2 = cast(bool, args.no_tier2)
    timeout = cast(float, args.timeout)
    max_workers = cast(int, args.max_workers)
    dry_run = cast(bool, args.dry_run)
    as_json = cast(bool, args.json)

    if not math.isfinite(timeout) or timeout <= 0.0:
        print(
            f"error: --timeout must be finite and > 0.0, got {timeout!r}",
            file=sys.stderr,
        )
        return 1

    if isinstance(max_workers, bool) or not (1 <= max_workers <= MAX_FETCH_WORKERS):
        print(
            f"error: --max-workers must be between 1 and {MAX_FETCH_WORKERS}, got {max_workers!r}",
            file=sys.stderr,
        )
        return 1

    try:
        import ets2_realism.cli as cli_pkg

        report = cli_pkg.run_price_fetch(
            lock_path=lock_path,
            baseline_dir=baseline_dir,
            allow_jump_iso2=frozenset(code.strip().upper() for code in allow_jumps if code.strip()),
            fx_only=fx_only,
            seed_offline=seed_offline,
            include_global=not no_global,
            include_tier2=not no_tier2,
            timeout=timeout,
            write_lock=not dry_run,
            max_workers=max_workers,
        )
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        print(f"error: price fetch failed: {redact_url_secrets(str(exc))}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = report.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if report.ok else 1

    status_label = "OK" if report.ok else "FAILED"
    mode_label = "dry-run" if report.dry_run else f"lock={report.lock_path}"
    if report.fx_only:
        print(
            f"FX fetch {status_label} ({mode_label}): "
            f"{report.fx_currencies_validated} currencies validated, "
            f"{len(report.alerts)} alerts."
        )
    else:
        print(
            f"Price fetch {status_label} ({mode_label}): "
            f"tier1={report.tier1_feeds_succeeded} ok/{report.tier1_feeds_failed} failed, "
            f"global_tier1={report.global_tier1_feeds_succeeded} ok/"
            f"{report.global_tier1_feeds_failed} failed, "
            f"tier2={report.tier2_feeds_succeeded} ok/{report.tier2_feeds_failed} failed, "
            f"countries={report.countries_updated} updated/{report.countries_fallback} fallback, "
            f"fx={report.fx_currencies_validated}, alerts={len(report.alerts)}."
        )
    for alert in report.alerts:
        print(
            f"  {alert.severity.upper()} {alert.code} [{alert.scope}]: {alert.detail}",
            file=sys.stderr if alert.severity == "error" else sys.stdout,
        )
    return 0 if report.ok else 1


def register_fetch_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``fetch`` subcommand."""
    fetch_parser = subparsers.add_parser(
        "fetch",
        help="Fetch live European FX rates and open fuel data into state/prices.lock.json.",
    )
    fetch_parser.add_argument(
        "--lock-path",
        type=Path,
        default=Path("state/prices.lock.json"),
        help="Path to the prices.lock.json state file (default: state/prices.lock.json).",
    )
    add_baseline_dir_arg(fetch_parser)
    fetch_parser.add_argument(
        "--allow-jump",
        action="append",
        default=None,
        help="Explicitly allow >25%% WoW price jump for an ISO-2 country code (repeatable).",
    )
    fetch_parser.add_argument(
        "--fx-only",
        action="store_true",
        help="Fetch and cross-validate multi-provider FX rates only.",
    )
    fetch_parser.add_argument(
        "--seed-offline",
        action="store_true",
        help="Deterministically seed state/prices.lock.json offline from 1.62 baseline.",
    )
    fetch_parser.add_argument(
        "--no-global",
        action="store_true",
        help="Skip non-EU Global Tier 1 fuel collectors (EU Core only).",
    )
    fetch_parser.add_argument(
        "--no-tier2",
        action="store_true",
        help="Skip Tier 2 guarded national portal scrapers.",
    )
    fetch_parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"Per-request HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    fetch_parser.add_argument(
        "--max-workers",
        type=int,
        default=DEFAULT_FETCH_MAX_WORKERS,
        help=(
            f"Maximum concurrent HTTP fetch workers (1-{MAX_FETCH_WORKERS}; "
            f"default: {DEFAULT_FETCH_MAX_WORKERS})."
        ),
    )
    fetch_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate fetched data without modifying --lock-path on disk.",
    )
    add_json_arg(fetch_parser, "Print FetchRunReport as JSON.")
    fetch_parser.set_defaults(handler=_handle_fetch)


__all__ = ["register_fetch_parser"]
