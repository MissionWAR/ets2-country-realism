"""Contract & security tests for GitHub Actions workflows under .github/workflows/."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
WORKFLOW_PATH = WORKFLOWS_DIR / "phase-a-release.yml"
CI_WORKFLOW_PATH = WORKFLOWS_DIR / "ci.yml"
OSM_AUDIT_WORKFLOW_PATH = WORKFLOWS_DIR / "osm-speed-audit.yml"
WORKSHOP_SPIKE_WORKFLOW_PATH = WORKFLOWS_DIR / "workshop-spike.yml"
WORKSHOP_PUBLISHING_DOC_PATH = REPO_ROOT / "docs" / "WORKSHOP_PUBLISHING.md"

_USES_LINE_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*(.+?)\s*$")
_PINNED_SHA_RE = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}(?:\s+#.*)?$"
)


def _extract_run_blocks(yaml_text: str) -> list[str]:
    """Extract all inline and multiline ``run:`` shell script bodies from a workflow file."""
    lines = yaml_text.splitlines()
    blocks: list[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        match = re.match(r"^(\s*(?:-\s+)?)run:\s*(.*)$", line)
        if match is None:
            idx += 1
            continue
        base_indent = len(line) - len(line.lstrip(" "))
        remainder = match.group(2).strip()
        if remainder in {"|", "|-", "|+", ">", ">-", ">+"}:
            body_lines: list[str] = []
            idx += 1
            while idx < len(lines):
                sub = lines[idx]
                if sub.strip() == "":
                    body_lines.append("")
                    idx += 1
                    continue
                sub_indent = len(sub) - len(sub.lstrip(" "))
                if sub_indent <= base_indent:
                    break
                body_lines.append(sub)
                idx += 1
            blocks.append("\n".join(body_lines))
        else:
            blocks.append(remainder)
            idx += 1
    return blocks


def _extract_embedded_python_snippets(run_blocks: list[str]) -> list[str]:
    """Extract embedded heredoc, ``python -c``, and ``python -`` snippets from ``run:`` blocks."""
    snippets: list[str] = []
    py_prefix = r"\bpython(?:3(?:\.\d+)?)?\b(?:\s+-[BuESsI]+)*"
    heredoc_re = re.compile(
        py_prefix + r"(?:\s+-)?\s+<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?\s*\n"
        r"(.*?)\n[ \t]*\1(?:\s|$)",
        re.DOTALL,
    )
    inline_c_re = re.compile(py_prefix + r"""\s+-c\s+(?:'(.*?)'|"(.*?)")""", re.DOTALL)
    stdin_dash_re = re.compile(py_prefix + r"\s+-(?=\s|$)(?!\s*<<)")
    for block in run_blocks:
        dedented = textwrap.dedent(block)
        for match in heredoc_re.finditer(dedented):
            snippets.append(textwrap.dedent(match.group(2)))
        for match in inline_c_re.finditer(dedented):
            body = match.group(1) if match.group(1) is not None else match.group(2)
            assert body is not None
            snippets.append(textwrap.dedent(body))
        for match in stdin_dash_re.finditer(dedented):
            snippets.append(match.group(0))
    return snippets


def test_extract_embedded_python_snippets_catches_heredoc_and_inline_python() -> None:
    """Prove the zero-inline-Python gate catches heredocs, single/double -c, and stdin -."""
    samples = [
        "uv run --offline python - <<'PY'\nprint('heredoc')\nPY\n",
        "uv run --offline python -c 'print(1)'",
        'uv run --offline python3 -c "print(2)"',
        "echo 'print(3)' | python -",
        "python3.12 -u -c 'print(4)'",
        "python <<'EOF'\nprint('bare-heredoc')\nEOF\n",
    ]
    extracted = _extract_embedded_python_snippets(samples)
    assert len(extracted) == 6
    assert "print('heredoc')" in extracted[0]
    assert extracted[1] == "print(1)"
    assert extracted[2] == "print(2)"
    assert extracted[3] == "python -"
    assert extracted[4] == "print(4)"
    assert "print('bare-heredoc')" in extracted[5]

    clean_blocks = [
        'uv venv "$TMP_SMOKE_DIR/venv" --python 3.12',
        "uv run --offline ets2-realism publish format-summary --mode pr-body",
        "uv run --offline ets2-realism audit format-summary --mode step-summary",
    ]
    assert _extract_embedded_python_snippets(clean_blocks) == []


def test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene() -> None:
    """Enforce universal 40-char SHA pinning, zero inline Python, and checkout hygiene (D-09)."""
    workflow_paths = sorted(WORKFLOWS_DIR.glob("*.y*ml"))
    assert workflow_paths, "Expected at least one GitHub Actions workflow under .github/workflows/"
    workflow_names = {p.name for p in workflow_paths}
    assert workflow_names >= {
        "ci.yml",
        "phase-a-release.yml",
        "osm-speed-audit.yml",
        "workshop-spike.yml",
    }

    for wf_path in workflow_paths:
        raw = wf_path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{wf_path.name} must not have a UTF-8 BOM"
        assert b"\r\n" not in raw, f"{wf_path.name} must use LF line endings only"
        assert b"\r" not in raw, f"{wf_path.name} must not contain bare CR characters"
        text = raw.decode("utf-8")

        uses_refs: list[str] = []
        for line in text.splitlines():
            match = _USES_LINE_RE.match(line)
            if match is not None:
                uses_refs.append(match.group(1))
        assert uses_refs, f"{wf_path.name} must declare at least one pinned `uses:` action"
        for ref in uses_refs:
            assert _PINNED_SHA_RE.match(ref) is not None, (
                f"{wf_path.name} uses unpinned or invalid action reference: {ref!r}"
            )

        run_blocks = _extract_run_blocks(text)
        for block in run_blocks:
            assert "${{" not in block, (
                f"Unsafe GitHub Actions expression inside run: block in {wf_path.name}:\n{block}"
            )
        snippets = _extract_embedded_python_snippets(run_blocks)
        assert snippets == [], (
            f"{wf_path.name} must contain zero inline Python; found: {snippets!r}"
        )

    # Read-only checkouts MUST set persist-credentials: false and MUST NOT grant contents: write
    for ro_path in (CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH, WORKSHOP_SPIKE_WORKFLOW_PATH):
        ro_text = ro_path.read_text("utf-8")
        assert "persist-credentials: false" in ro_text, (
            f"{ro_path.name} must set persist-credentials: false on actions/checkout"
        )
        assert "contents: write" not in ro_text, f"{ro_path.name} must not grant contents: write"

    # phase-a-release.yml pushes release/phase-a-weekly via git push --force (D-08)
    release_text = WORKFLOW_PATH.read_text("utf-8")
    assert "persist-credentials: false" not in release_text


def test_phase_a_workflow_exists_and_uses_utf8_lf_hygiene() -> None:
    assert WORKFLOW_PATH.is_file(), ".github/workflows/phase-a-release.yml must exist"
    raw = WORKFLOW_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "Workflow must not have a UTF-8 BOM"
    assert b"\r\n" not in raw, "Workflow must use LF line endings only"
    assert b"\r" not in raw, "Workflow must not contain bare CR characters"
    raw.decode("utf-8")


def test_phase_a_workflow_triggers_permissions_and_ci_isolation() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    # Required schedule & manual dispatch triggers
    assert 'cron: "0 6 * * 5"' in text
    assert "workflow_dispatch:" in text
    assert "force_run:" in text
    assert "type: boolean" in text
    assert "default: false" in text

    # T-02-13: Forbid PR triggers on write-scoped release workflow
    assert re.search(r"^\s*pull_request\s*:", text, re.MULTILINE) is None
    assert re.search(r"^\s*pull_request_target\s*:", text, re.MULTILINE) is None

    # Least-privilege write permissions strictly scoped to release workflow
    assert "permissions:" in text
    assert "contents: write" in text
    assert "pull-requests: write" in text

    # ci.yml remains strictly read-only
    ci_text = CI_WORKFLOW_PATH.read_text("utf-8")
    assert "contents: read" in ci_text
    assert "contents: write" not in ci_text
    assert "pull-requests: write" not in ci_text


def test_phase_a_workflow_pinned_actions_commands_and_persistent_pr() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    required_fragments = (
        "runs-on: ubuntu-latest",
        "timeout-minutes: 20",
        "group: phase-a-release",
        "cancel-in-progress: false",
        "actions/checkout@",
        "astral-sh/setup-uv@",
        "actions/upload-artifact@",
        "uv sync --locked",
        "uv run --offline pytest -q --tb=short",
        "ets2-realism publish release",
        "ets2-realism publish format-summary",
        "ets2-realism validate workshop",
        "ets2-realism validate local",
        "release/phase-a-weekly",
        "github-actions[bot]",
        "gh pr list",
        "gh pr edit",
        "gh pr create",
        "GH_TOKEN: ${{ github.token }}",
        'if [ -f "$f" ]; then git add "$f"; fi',
        "(github.event_name == 'schedule' || github.ref == 'refs/heads/master')",
        "git push --force origin HEAD:release/phase-a-weekly",
    )
    for fragment in required_fragments:
        assert fragment in text, f"Missing required workflow fragment: {fragment!r}"

    # Weekly release pytest remains fast and un-instrumented (D-05)
    assert "--cov" not in text

    # Checkout credentials stay enabled for bot branch push (D-08)
    assert "persist-credentials: false" not in text

    # No third-party PR actions (T-02-SC)
    assert "peter-evans/create-pull-request" not in text
    assert "create-pull-request@" not in text

    # Dedicated bot branch push must not rely on bare --force-with-lease under shallow checkout
    assert "--force-with-lease" not in text


def test_phase_a_workflow_zero_steam_secrets() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")
    forbidden_tokens = (
        "STEAM_USERNAME",
        "STEAM_PASSWORD",
        "STEAM_SHARED_SECRET",
        "steamcmd",
        "secrets.STEAM",
    )
    lower_text = text.lower()
    for token in forbidden_tokens:
        assert token not in text, f"Forbidden Steam credential reference found: {token!r}"
        assert token.lower() not in lower_text, (
            f"Forbidden Steam credential reference found (case-insensitive): {token!r}"
        )


def test_phase_a_workflow_injection_safety_and_job_level_force_run() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    # Job-level FORCE_RUN env must live under jobs.release-phase-a before steps:
    job_pos = text.index("release-phase-a:")
    steps_pos = text.index("steps:", job_pos)
    job_header = text[job_pos:steps_pos]
    assert "env:" in job_header
    assert "FORCE_RUN: ${{ inputs.force_run }}" in job_header

    # Artifact upload step must observe both env.FORCE_RUN and steps.release.outputs.force_run
    assert "env.FORCE_RUN == 'true'" in text
    assert "steps.release.outputs.force_run == 'true'" in text
    assert "steps.release.outputs.any_changed == 'true'" in text

    # T-02-12: Zero GitHub Actions expression interpolation inside run: shell bodies
    run_blocks = _extract_run_blocks(text)
    assert len(run_blocks) >= 4
    for block in run_blocks:
        assert "${{ github.event.inputs." not in block
        assert "${{ inputs." not in block
        assert "${{" not in block, f"Unsafe GitHub Actions expression inside run: block:\n{block}"


def test_phase_a_workflow_d03_d05_d08_fetch_step_and_prices_lock_pr_staging() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    # Online fetch step runs BEFORE offline publish release (D-05)
    fetch_cmd = (
        "ets2-realism fetch --lock-path state/prices.lock.json --json > dist/fetch_summary.json"
    )
    release_cmd = "ets2-realism publish release"
    assert fetch_cmd in text
    assert release_cmd in text
    assert text.index(fetch_cmd) < text.index(release_cmd)

    # Optional Tankerkönig secret passed strictly via step-level env: (D-03 / T-03-16)
    assert "TANKERKOENIG_API_KEY: ${{ secrets.TANKERKOENIG_API_KEY }}" in text
    assert "--prices-lock state/prices.lock.json" in text
    assert "dist/fetch_summary.json" in text

    # Persistent Release PR stages state/prices.lock.json alongside published ledger & changelogs
    assert (
        "for f in state/published.json state/prices.lock.json "
        "CHANGELOG_SUMMER.md CHANGELOG_WINTER.md; do" in text
    )

    # Guarded step summary and PR body delegate to `ets2-realism publish format-summary` (D-02)
    assert "GITHUB_STEP_SUMMARY" in text
    assert '[ -n "${GITHUB_STEP_SUMMARY:-}" ] && [ -f dist/fetch_summary.json ]' in text
    assert (
        "uv run --offline ets2-realism publish format-summary --mode step-summary "
        '--fetch-summary dist/fetch_summary.json --out "$GITHUB_STEP_SUMMARY" --append' in text
    )
    assert (
        "PR_BODY=$(uv run --offline ets2-realism publish format-summary --mode pr-body "
        "--fetch-summary dist/fetch_summary.json)" in text
    )

    # ci.yml remains read-only and never runs ets2-realism fetch or reads live API secrets
    ci_text = CI_WORKFLOW_PATH.read_text("utf-8")
    assert "ets2-realism fetch" not in ci_text
    assert "TANKERKOENIG_API_KEY" not in ci_text
    assert "uv run pytest" in ci_text


def test_phase_a_workflow_verifies_and_publishes_rolling_snapshots_latest_release() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    # Verify best-effort prior snapshot download wired into --previous-snapshots-dir
    assert "gh release download snapshots-latest" in text
    assert "--previous-snapshots-dir /tmp/prev-snapshots" in text

    # Verify v1 snapshots against SHA256SUMS.txt before upload/publish
    verify_summer = (
        "uv run --offline ets2-realism registry snapshot-verify "
        "dist/snapshots/realism-snapshot-summer.json "
        "--checksums dist/snapshots/SHA256SUMS.txt --expected-edition summer"
    )
    verify_winter = (
        "uv run --offline ets2-realism registry snapshot-verify "
        "dist/snapshots/realism-snapshot-winter.json "
        "--checksums dist/snapshots/SHA256SUMS.txt --expected-edition winter"
    )
    assert verify_summer in text
    assert verify_winter in text

    # Rolling public snapshots-latest GitHub Release publishing step (D-03, T-04-02, MD-06, LO-02)
    required_release_fragments = (
        'TAG="snapshots-latest"',
        "dist/snapshots/realism-snapshot-summer.json",
        "dist/snapshots/realism-snapshot-winter.json",
        "dist/snapshots/SHA256SUMS.txt",
        'gh api "repos/${GITHUB_REPOSITORY}/releases/tags/${TAG}" --silent',
        'elif grep -q "HTTP 404" "$API_ERR"; then',
        'gh release upload "$TAG" "${ASSETS[@]}" --clobber',
        'gh release create "$TAG" "${ASSETS[@]}"',
        "GH_TOKEN: ${{ github.token }}",
        "uv run --offline ets2-realism publish format-summary --mode github-output "
        '--release-summary dist/release_summary.json --out "$GITHUB_OUTPUT" --append',
        "(steps.release.outputs.any_changed == 'true' "
        "|| steps.release.outputs.snapshots_changed == 'true' "
        "|| env.FORCE_RUN == 'true' "
        "|| steps.release.outputs.force_run == 'true') && "
        "(github.event_name == 'schedule' || github.ref == 'refs/heads/master')",
        "(steps.release.outputs.any_changed == 'true' "
        "|| steps.release.outputs.snapshots_changed == 'true') && "
        "(github.event_name == 'schedule' || github.ref == 'refs/heads/master')",
    )
    for fragment in required_release_fragments:
        assert fragment in text, f"Missing rolling snapshots-latest fragment: {fragment!r}"

    # LO-02: must NOT mask 401/403/5xx API errors via bare `if gh release view`
    assert 'if gh release view "$TAG"' not in text

    # Verify snapshot-verify runs BEFORE snapshots-latest GitHub Release upload
    assert text.index(verify_summer) < text.index('TAG="snapshots-latest"')
    assert text.index(verify_winter) < text.index('TAG="snapshots-latest"')


def test_phase_a_workflow_wires_optional_global_tier1_secrets_and_format_summary_cli() -> None:
    text = WORKFLOW_PATH.read_text("utf-8")

    # Optional non-EU Tier 1 secrets passed strictly via step-level env: (D-01, T-10-16)
    assert "EIA_API_KEY: ${{ secrets.EIA_API_KEY }}" in text
    assert "OPINET_API_KEY: ${{ secrets.OPINET_API_KEY }}" in text
    assert "CNE_API_TOKEN: ${{ secrets.CNE_API_TOKEN }}" in text

    # All 3 summary/output modes delegate to `publish format-summary` with zero inline Python
    assert text.count("ets2-realism publish format-summary") == 3
    run_blocks = _extract_run_blocks(text)
    for block in run_blocks:
        assert "${{" not in block
    assert _extract_embedded_python_snippets(run_blocks) == []

    # ci.yml and osm-speed-audit.yml remain strictly free of live API secrets
    for other_path in (CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH):
        other_text = other_path.read_text("utf-8")
        assert "TANKERKOENIG_API_KEY" not in other_text
        assert "EIA_API_KEY" not in other_text
        assert "OPINET_API_KEY" not in other_text
        assert "CNE_API_TOKEN" not in other_text


def test_osm_speed_audit_workflow_exists_utf8_lf_and_zero_git_writes() -> None:
    """Verify .github/workflows/osm-speed-audit.yml hygiene, permissions, and zero Git writes."""
    assert OSM_AUDIT_WORKFLOW_PATH.is_file(), ".github/workflows/osm-speed-audit.yml must exist"
    raw = OSM_AUDIT_WORKFLOW_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "Workflow must not have a UTF-8 BOM"
    assert b"\r\n" not in raw, "Workflow must use LF line endings only"
    assert b"\r" not in raw, "Workflow must not contain bare CR characters"
    text = raw.decode("utf-8")

    # Monthly 1st-Monday 07:00 UTC schedule + manual workflow_dispatch (iso2, overpass)
    assert 'cron: "0 7 1-7 * 1"' in text
    assert "workflow_dispatch:" in text
    assert "iso2:" in text
    assert "overpass:" in text

    # Strictly forbid PR triggers on issue-writing workflow (T-05-15)
    assert re.search(r"^\s*pull_request\s*:", text, re.MULTILINE) is None
    assert re.search(r"^\s*pull_request_target\s*:", text, re.MULTILINE) is None

    # Least-privilege permissions: contents: read + issues: write (NEVER contents: write!)
    assert "permissions:" in text
    assert "contents: read" in text
    assert "issues: write" in text
    assert "contents: write" not in text

    # Concurrency group prevents interleaved issue updates
    assert "group: osm-speed-audit" in text
    assert "cancel-in-progress: false" in text

    # Read-only checkout hardening (D-08)
    assert "persist-credentials: false" in text

    # Physically zero Git write commands anywhere in the workflow (D-14)
    for forbidden_git_cmd in ("git add", "git commit", "git push"):
        assert forbidden_git_cmd not in text, (
            f"Forbidden Git write command {forbidden_git_cmd!r} in osm-speed-audit.yml"
        )


def test_osm_speed_audit_workflow_injection_safety_actions_and_rolling_issue() -> None:
    """Verify env-only inputs, zero ${{ in run:, pinned actions, CLI format-summary, and issue."""
    text = OSM_AUDIT_WORKFLOW_PATH.read_text("utf-8")

    required_fragments = (
        "runs-on: ubuntu-latest",
        "actions/checkout@",
        "persist-credentials: false",
        "astral-sh/setup-uv@",
        "actions/upload-artifact@",
        "uv sync --locked",
        "AUDIT_ISO2: ${{ inputs.iso2 }}",
        "AUDIT_OVERPASS: ${{ inputs.overpass }}",
        "GH_TOKEN: ${{ github.token }}",
        "ets2-realism audit osm-speeds",
        "dist/audit/osm_speed_drift_report.md",
        "dist/audit/osm_speed_drift_report.json",
        "dist/audit/osm_issue_body.md",
        "uv run --offline ets2-realism audit format-summary --mode github-output "
        '--report-json dist/audit/osm_speed_drift_report.json --out "$GITHUB_OUTPUT" --append',
        '[ -n "${GITHUB_STEP_SUMMARY:-}" ] && [ -f dist/audit/osm_speed_drift_report.json ]',
        "uv run --offline ets2-realism audit format-summary --mode step-summary "
        "--report-json dist/audit/osm_speed_drift_report.json "
        '--out "$GITHUB_STEP_SUMMARY" --append',
        "uv run --offline ets2-realism audit format-summary --mode issue-body "
        "--report-md dist/audit/osm_speed_drift_report.md --max-chars 58000 "
        '--artifact-name osm-speed-drift-report --out "$ISSUE_BODY_FILE"',
        "osm-speed-drift-report",
        "GITHUB_STEP_SUMMARY",
        "osm-audit",
        "gh issue list",
        "gh issue edit",
        "gh issue create",
        "gh issue close",
        "unacknowledged_drift_count",
    )
    for fragment in required_fragments:
        assert fragment in text, f"Missing required osm-speed-audit.yml fragment: {fragment!r}"

    assert text.count("ets2-realism audit format-summary") == 3

    # Zero third-party GitHub Issue actions (T-05-SC)
    assert "actions/github-script" not in text
    assert "JasonEtco/create-an-issue" not in text

    # Zero GitHub Actions expression interpolation and zero inline Python inside run: blocks
    run_blocks = _extract_run_blocks(text)
    assert len(run_blocks) >= 3
    for block in run_blocks:
        assert "${{" not in block, f"Unsafe GitHub Actions expression inside run: block:\n{block}"
    assert _extract_embedded_python_snippets(run_blocks) == []


def _extract_job_block(yaml_text: str, job_name: str) -> str:
    """Slice a top-level job block (2-space indented under ``jobs:``) out of a workflow YAML."""
    lines = yaml_text.splitlines()
    jobs_idx: int | None = None
    for idx, line in enumerate(lines):
        if re.match(r"^jobs:\s*(?:#.*)?$", line):
            jobs_idx = idx
            break
    assert jobs_idx is not None, "Workflow YAML is missing top-level 'jobs:' section"

    target_header = f"  {job_name}:"
    start_idx: int | None = None
    for idx in range(jobs_idx + 1, len(lines)):
        line = lines[idx]
        if line and not line.startswith(" ") and not line.startswith("#"):
            break
        if line.startswith(target_header) and (
            len(line) == len(target_header) or line[len(target_header)].isspace()
        ):
            start_idx = idx
            break
    assert start_idx is not None, f"Missing job {job_name!r} under top-level 'jobs:' section"

    end_idx = len(lines)
    sibling_job_re = re.compile(r"^  [A-Za-z0-9_-]+:\s*(?:#.*)?$")
    for idx in range(start_idx + 1, len(lines)):
        line = lines[idx]
        if line and not line.startswith(" ") and not line.startswith("#"):
            end_idx = idx
            break
        if sibling_job_re.match(line):
            end_idx = idx
            break

    return "\n".join(lines[start_idx:end_idx])


def test_workshop_spike_workflow_exists_dormant_triggers_read_only_and_zero_git_writes() -> None:
    """Verify workshop-spike.yml hygiene, dormant cron, read-only permissions, and zero writes."""
    assert WORKSHOP_SPIKE_WORKFLOW_PATH.is_file(), ".github/workflows/workshop-spike.yml must exist"
    raw = WORKSHOP_SPIKE_WORKFLOW_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "Workflow must not have a UTF-8 BOM"
    assert b"\r\n" not in raw, "Workflow must use LF line endings only"
    assert b"\r" not in raw, "Workflow must not contain bare CR characters"
    assert raw.endswith(b"\n"), "Workflow must end with a trailing LF newline"
    text = raw.decode("utf-8")

    # Active workflow_dispatch with edition, layout, and auth_mode choice inputs (D-10)
    assert "workflow_dispatch:" in text
    for required_input_fragment in (
        "edition:",
        "layout:",
        "auth_mode:",
        "- summer",
        "- winter",
        "- dir",
        "- zip",
        "- totp",
        "- config_vdf",
        "default: summer",
        "default: dir",
        "default: totp",
    ):
        assert required_input_fragment in text, (
            f"Missing workflow_dispatch fragment in workshop-spike.yml: {required_input_fragment!r}"
        )

    # Dormant-by-default daily cron: zero active schedule:, commented template preserved (D-10)
    assert re.search(r"^\s*schedule\s*:", text, re.MULTILINE) is None, (
        "workshop-spike.yml must NOT activate an uncommented schedule: cron by default"
    )
    assert "# schedule:" in text
    assert '#   - cron: "0 9 * * *"' in text

    # T-13-24: Strictly forbid pull_request and pull_request_target triggers
    assert re.search(r"^\s*pull_request\s*:", text, re.MULTILINE) is None
    assert re.search(r"^\s*pull_request_target\s*:", text, re.MULTILINE) is None

    # T-13-28: Least-privilege read-only permissions, concurrency guard, and zero Git writes
    assert "permissions:" in text
    assert "contents: read" in text
    for forbidden_perm in ("contents: write", "pull-requests: write", "issues: write"):
        assert forbidden_perm not in text, (
            f"Forbidden permission {forbidden_perm!r} in workshop-spike.yml"
        )
    assert "group: workshop-spike" in text
    assert "cancel-in-progress: false" in text
    assert text.count("persist-credentials: false") >= 2, (
        "Both build-and-validate and publish-sandbox checkouts must set persist-credentials: false"
    )
    for forbidden_git_cmd in ("git add", "git commit", "git push"):
        assert forbidden_git_cmd not in text, (
            f"Forbidden Git write command {forbidden_git_cmd!r} in workshop-spike.yml"
        )

    # Clean-room zero-taint hygiene
    collector = ValidationCollector()
    check_license_taint_bytes(raw, ".github/workflows/workshop-spike.yml", collector)
    report = collector.build_report(".github/workflows/workshop-spike.yml", "workshop")
    assert report.ok is True, f"License taint detected in workshop-spike.yml: {report.issues}"
    assert report.issues == []


def test_workshop_spike_workflow_two_job_secret_isolation_and_native_steamcmd() -> None:
    """Verify strict 2-job secret isolation, native SteamCMD, ordering, and receipt-only upload."""
    assert WORKSHOP_SPIKE_WORKFLOW_PATH.is_file(), ".github/workflows/workshop-spike.yml must exist"
    text = WORKSHOP_SPIKE_WORKFLOW_PATH.read_text("utf-8")

    # Strict 2-job ordering: build-and-validate precedes publish-sandbox
    build_block = _extract_job_block(text, "build-and-validate")
    publish_block = _extract_job_block(text, "publish-sandbox")
    assert text.index("  build-and-validate:") < text.index("  publish-sandbox:")

    # T-13-24: Job 1 build-and-validate must have zero Steam secrets, environments, or steamcmd
    build_lower = build_block.lower()
    for forbidden_in_build in (
        "environment:",
        "workshop-sandbox",
        "steam_",
        "secrets.steam",
        "steamcmd",
    ):
        assert forbidden_in_build not in build_lower, (
            f"Secret-isolation violation in build-and-validate: found {forbidden_in_build!r}"
        )
    assert "ets2-realism package build" in build_block
    assert "ets2-realism validate workshop" in build_block
    assert "ets2-realism audit taint" in build_block
    assert "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02" in build_block
    assert "workshop-spike-payload" in build_block

    # T-13-24 / T-13-26: Job 2 publish-sandbox isolates secrets to workshop-sandbox + native binary
    assert "needs: build-and-validate" in publish_block
    assert "environment: workshop-sandbox" in publish_block
    assert "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093" in publish_block
    assert "lib32gcc-s1" in publish_block
    assert "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz" in publish_block
    assert "STEAM_SANDBOX_ITEM_ID: ${{ secrets.STEAM_SANDBOX_ITEM_ID }}" in publish_block
    assert "STEAM_USERNAME: ${{ secrets.STEAM_USERNAME }}" in publish_block
    assert "STEAM_PASSWORD: ${{ secrets.STEAM_PASSWORD }}" in publish_block
    assert "STEAM_SHARED_SECRET: ${{ secrets.STEAM_SHARED_SECRET }}" in publish_block
    assert "STEAM_CONFIG_VDF: ${{ secrets.STEAM_CONFIG_VDF }}" in publish_block

    # Strict step ordering inside publish-sandbox
    ordered_markers = (
        "actions/download-artifact@",
        "ets2-realism validate workshop",
        "ets2-realism audit taint",
        "steamcmd_linux.tar.gz",
        "ets2-realism publish steamcmd-prep",
        "ets2-realism publish steamcmd-run",
        "ets2-realism publish format-summary",
        "actions/upload-artifact@",
    )
    positions: list[int] = []
    for marker in ordered_markers:
        assert marker in publish_block, f"Missing marker {marker!r} in publish-sandbox"
        positions.append(publish_block.index(marker))
    order_map = dict(zip(ordered_markers, positions, strict=True))
    assert positions == sorted(positions), f"publish-sandbox step ordering violated: {order_map}"
    assert "--mode receipt-summary" in publish_block
    assert "workshop-spike-receipt" in publish_block
    assert "dist/receipts/workshop-spike-receipt.json" in publish_block
    assert publish_block.count("if: always()") >= 2

    # T-13-27: Receipt upload step must upload ONLY dist/receipts/workshop-spike-receipt.json
    receipt_upload_tail = publish_block[publish_block.index("actions/upload-artifact@") :]
    assert "dist/receipts/workshop-spike-receipt.json" in receipt_upload_tail
    for forbidden_upload_token in ("$RUNNER_TEMP", "workshop.vdf", "workshop-stage", "Steam"):
        assert forbidden_upload_token not in receipt_upload_tail, (
            f"Receipt upload block must not expose {forbidden_upload_token!r}"
        )

    # T-13-26 / T-13-27: Forbid third-party SteamCMD actions, Docker, shell tracing, raw Steam logs
    lower_text = text.lower()
    for forbidden_global in (
        "buildalon",
        "m00nl1ght",
        "game-ci",
        "docker ",
        "docker://",
        "set -x",
        "steam/logs",
        "~/steam",
    ):
        assert forbidden_global not in lower_text, (
            f"Forbidden token {forbidden_global!r} found in workshop-spike.yml"
        )
    assert re.search(r"^\s*container\s*:", text, re.MULTILINE) is None, (
        "workshop-spike.yml must not run inside a Docker container:"
    )
    assert re.search(r"(?<![A-Za-z0-9_/$])steamcmd/steamcmd(?::|\s|$)", lower_text) is None, (
        "workshop-spike.yml must not reference the steamcmd/steamcmd Docker image"
    )

    # T-13-25: Zero ${{ interpolation or embedded Python inside any run: block
    run_blocks = _extract_run_blocks(text)
    assert len(run_blocks) >= 6
    for block in run_blocks:
        assert "${{" not in block, f"Unsafe GitHub Actions expression inside run: block:\n{block}"
    assert _extract_embedded_python_snippets(run_blocks) == []


def test_workshop_publishing_runbook_exists_hygiene_sections_and_zero_taint() -> None:
    """Verify docs/WORKSHOP_PUBLISHING.md hygiene, safety guidance, CLI cross-link, and taint."""
    assert WORKSHOP_PUBLISHING_DOC_PATH.is_file(), "docs/WORKSHOP_PUBLISHING.md must exist"
    raw = WORKSHOP_PUBLISHING_DOC_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "WORKSHOP_PUBLISHING.md must not have a UTF-8 BOM"
    assert b"\r\n" not in raw, "WORKSHOP_PUBLISHING.md must use LF line endings only"
    assert b"\r" not in raw, "WORKSHOP_PUBLISHING.md must not contain bare CR characters"
    assert raw.endswith(b"\n"), "WORKSHOP_PUBLISHING.md must end with a trailing LF newline"
    text = raw.decode("utf-8")

    # Zero stale tokens or workstation-specific paths
    stale_patterns = (
        ("legacy version 0.1.0", re.compile(r"\b0\.1\.0\b")),
        ("monolithic cli.py reference", re.compile(r"(?<![A-Za-z0-9_])cli\.py\b")),
        ("ETS2Data workstation folder", re.compile(r"\bETS2Data\b", re.IGNORECASE)),
        ("Windows D:\\ workstation path", re.compile(r"(?<![A-Za-z0-9])D:\\", re.IGNORECASE)),
        ("retired Tier 2 portal ru_rosstat", re.compile(r"\bru_rosstat\b")),
        ("retired Tier 2 portal il_moe", re.compile(r"\bil_moe\b")),
        ("retired Tier 2 portal ae_moei", re.compile(r"\bae_moei\b")),
        ("retired Tier 2 portal za_dmre_cef", re.compile(r"\bza_dmre_cef\b")),
        ("retired Tier 2 portal ng_nbs", re.compile(r"\bng_nbs\b")),
    )
    for label, pattern in stale_patterns:
        assert pattern.search(text) is None, f"Stale token ({label}) in docs/WORKSHOP_PUBLISHING.md"

    # Required local-first + optional spike sections, commands, and safety warnings (D-01/D-11/D-12)
    required_tokens = (
        "phase-a-release-bundle",
        "421800",
        "publish gate",
        "steamcmd-prep",
        "steamcmd-run",
        "finalize-ledger",
        "workshop-sandbox",
        "STEAM_SANDBOX_ITEM_ID",
        "STEAM_SHARED_SECRET",
        "STEAM_CONFIG_VDF",
        "visibility: 2",
        "76561198446171414",
        "game.log.txt",
        "mod_items_data.sii",
        "Phase 14",
    )
    for token in required_tokens:
        assert token in text, f"Missing required runbook token {token!r} in WORKSHOP_PUBLISHING.md"

    # Local-first Friday upload guidance MUST precede optional cloud workshop-sandbox spike (D-01)
    assert text.index("Easy Local Friday Upload") < text.index("Optional Cloud Hidden-Item Spike")

    # T-13-28: Mandatory backup instruction before clearing mod_items_data.sii
    mod_items_pos = text.index("mod_items_data.sii")
    mod_items_window = text[max(0, mod_items_pos - 240) : mod_items_pos + 400].lower()
    assert ("back up" in mod_items_window) or ("backup" in mod_items_window), (
        "WORKSHOP_PUBLISHING.md must explicitly instruct backing up "
        "mod_items_data.sii before clearing"
    )

    # docs/CLI_REFERENCE.md must link cleanly to WORKSHOP_PUBLISHING.md
    cli_ref_text = (REPO_ROOT / "docs" / "CLI_REFERENCE.md").read_text("utf-8")
    assert "[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)" in cli_ref_text, (
        "docs/CLI_REFERENCE.md must include a relative cross-reference to WORKSHOP_PUBLISHING.md"
    )

    # Clean-room zero-taint verification on BOTH workshop-spike.yml and docs/WORKSHOP_PUBLISHING.md
    for label, path in (
        (".github/workflows/workshop-spike.yml", WORKSHOP_SPIKE_WORKFLOW_PATH),
        ("docs/WORKSHOP_PUBLISHING.md", WORKSHOP_PUBLISHING_DOC_PATH),
    ):
        collector = ValidationCollector()
        check_license_taint_bytes(path.read_bytes(), label, collector)
        report = collector.build_report(label, "workshop")
        assert report.ok is True, f"License taint detected in {label}: {report.issues}"
        assert report.issues == []
