"""Phase A release ledger, changelog rendering, and release orchestration."""

from __future__ import annotations

from ets2_realism.publish.changelog import render_edition_changelog
from ets2_realism.publish.ledger import (
    CANONICAL_VERSION_SENTINEL,
    PublishedEditionState,
    PublishedLedger,
    compute_workshop_canonical_sha256,
    load_published_ledger,
    resolve_next_package_version,
    serialize_ledger_bytes,
    write_published_ledger,
)
from ets2_realism.publish.release import (
    EditionReleaseResult,
    PhaseAReleaseSummary,
    run_phase_a_release,
)
from ets2_realism.publish.workflow_summary import (
    load_fetch_summary_json,
    render_fetch_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
)

__all__ = [
    "CANONICAL_VERSION_SENTINEL",
    "EditionReleaseResult",
    "PhaseAReleaseSummary",
    "PublishedEditionState",
    "PublishedLedger",
    "compute_workshop_canonical_sha256",
    "load_fetch_summary_json",
    "load_published_ledger",
    "render_edition_changelog",
    "render_fetch_step_summary_markdown",
    "render_release_github_outputs",
    "render_release_pr_body_markdown",
    "resolve_next_package_version",
    "run_phase_a_release",
    "serialize_ledger_bytes",
    "write_published_ledger",
]
