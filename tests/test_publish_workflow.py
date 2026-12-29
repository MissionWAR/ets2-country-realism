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
        assert raw.endswith(b"\n"), f"{wf_path.name} must end with a trailing LF newline"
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

    # Read-only workflows MUST set persist-credentials: false and MUST NOT grant contents: write
    for ro_path in (CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH, WORKSHOP_SPIKE_WORKFLOW_PATH):
        ro_text = ro_path.read_text("utf-8")
        assert "persist-credentials: false" in ro_text, (
            f"{ro_path.name} must set persist-credentials: false on actions/checkout"
        )
        assert "contents: write" not in ro_text, f"{ro_path.name} must not grant contents: write"

    # phase-a-release.yml enforces job-scoped checkout hygiene:
    # read-only build and Workshop publish jobs disable persisted credentials, while
    # finalize-release retains checkout credentials to push release/phase-a-weekly (T-14-13).
    release_text = WORKFLOW_PATH.read_text("utf-8")
    for ro_job in ("build-and-validate", "publish-workshop-summer", "publish-workshop-winter"):
        job_block = _extract_job_block(release_text, ro_job)
        assert "persist-credentials: false" in job_block, (
            f"Read-only job {ro_job!r} in phase-a-release.yml must set persist-credentials: false"
        )
    finalize_block = _extract_job_block(release_text, "finalize-release")
    assert "persist-credentials: false" not in finalize_block, (
        "finalize-release must retain checkout credentials to push release/phase-a-weekly"
    )


def test_phase_a_workflow_exists_uses_utf8_lf_trailing_lf_and_zero_taint() -> None:
    """Verify phase-a-release.yml encoding hygiene and clean-room zero-taint status (PUB-07)."""
    assert WORKFLOW_PATH.is_file(), ".github/workflows/phase-a-release.yml must exist"
    raw = WORKFLOW_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "Workflow must not have a UTF-8 BOM"
    assert b"\r\n" not in raw, "Workflow must use LF line endings only"
    assert b"\r" not in raw, "Workflow must not contain bare CR characters"
    assert raw.endswith(b"\n"), "Workflow must end with a trailing LF newline"
    raw.decode("utf-8")

    collector = ValidationCollector()
    check_license_taint_bytes(raw, ".github/workflows/phase-a-release.yml", collector)
    report = collector.build_report(".github/workflows/phase-a-release.yml", "workshop")
    assert report.ok is True, f"License taint detected in phase-a-release.yml: {report.issues}"
    assert report.issues == []


def test_phase_a_workflow_triggers_top_level_permissions_concurrency_and_ci_isolation() -> None:
    """Verify Friday schedule, safe dispatch inputs, top-level read-only perms, and 4-job order."""
    text = WORKFLOW_PATH.read_text("utf-8")
    top_level = text[: text.index("\njobs:")]

    # Required schedule & manual workflow_dispatch inputs (D-14, PUB-07)
    assert 'cron: "0 6 * * 5"' in top_level
    assert "workflow_dispatch:" in top_level
    for required_input_fragment in (
        "dry_run:",
        "default: true",
        "target_edition:",
        "type: choice",
        "- all",
        "- summer",
        "- winter",
        "default: all",
        "force_publish_override:",
        "type: boolean",
        "default: false",
    ):
        assert required_input_fragment in top_level, (
            f"Missing trigger/input fragment in phase-a-release.yml: {required_input_fragment!r}"
        )

    # T-14-11: Strictly forbid pull_request and pull_request_target triggers
    assert re.search(r"^\s*pull_request\s*:", text, re.MULTILINE) is None
    assert re.search(r"^\s*pull_request_target\s*:", text, re.MULTILINE) is None

    # T-14-13: Top-level permissions MUST be strictly read-only; writes belong on finalize-release
    assert "permissions:" in top_level
    assert "contents: read" in top_level
    for forbidden_top_perm in ("contents: write", "pull-requests: write", "issues: write"):
        assert forbidden_top_perm not in top_level, (
            f"Top-level phase-a-release.yml must not grant {forbidden_top_perm!r}"
        )

    # Concurrency guard prevents overlapping weekly releases (PUB-06)
    assert "group: phase-a-release" in top_level
    assert "cancel-in-progress: false" in top_level

    # Exact 4-job topology ordering (D-01..D-04, D-10)
    job_markers = (
        "  build-and-validate:",
        "  publish-workshop-summer:",
        "  publish-workshop-winter:",
        "  finalize-release:",
    )
    job_positions = [text.index(marker) for marker in job_markers]
    assert job_positions == sorted(job_positions), "4-job declaration ordering violated"

    # Weekly release pytest remains fast and un-instrumented
    assert "--cov" not in text

    # ci.yml and osm-speed-audit.yml remain strictly isolated from live API secrets & writes
    ci_text = CI_WORKFLOW_PATH.read_text("utf-8")
    assert "contents: read" in ci_text
    assert "contents: write" not in ci_text
    assert "pull-requests: write" not in ci_text
    assert "ets2-realism fetch" not in ci_text
    assert "uv run pytest" in ci_text
    for other_path in (CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH):
        other_text = other_path.read_text("utf-8")
        for secret_name in (
            "TANKERKOENIG_API_KEY",
            "EIA_API_KEY",
            "OPINET_API_KEY",
            "CNE_API_TOKEN",
        ):
            assert secret_name not in other_text


def test_phase_a_workflow_job1_build_and_validate_isolation_inputs_and_gate() -> None:
    """Verify Job 1 build-and-validate stays secret-free, read-only, normalized, and gated."""
    text = WORKFLOW_PATH.read_text("utf-8")
    build_block = _extract_job_block(text, "build-and-validate")

    # T-14-12 / T-14-13: Strictly zero Steam secrets, environments, steamcmd, or write permissions
    build_lower = build_block.lower()
    for forbidden_in_build in (
        "environment:",
        "workshop-summer",
        "workshop-winter",
        "steam_",
        "secrets.steam",
        "steamcmd",
        "contents: write",
        "pull-requests: write",
        "issues: write",
        "--write-state",
    ):
        assert forbidden_in_build not in build_lower, (
            f"Isolation violation in build-and-validate: found {forbidden_in_build!r}"
        )

    required_build_fragments = (
        "runs-on: ubuntu-latest",
        "timeout-minutes: 20",
        "persist-credentials: false",
        "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86",
        "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
        "uv sync --locked",
        "EVENT_NAME: ${{ github.event_name }}",
        "INPUT_DRY_RUN: ${{ inputs.dry_run }}",
        "INPUT_TARGET_EDITION: ${{ inputs.target_edition }}",
        "INPUT_FORCE_PUBLISH_OVERRIDE: ${{ inputs.force_publish_override }}",
        "VAR_ENABLE_CLOUD_PHASE_B: ${{ vars.ENABLE_CLOUD_PHASE_B }}",
        'case "$TARGET_EDITION" in',
        "effective_dry_run:",
        "target_edition:",
        "force_publish_override:",
        "cloud_phase_b_enabled:",
        "gate_allowed:",
        "uv run --offline ruff check",
        "uv run --offline ruff format --check",
        "uv run --offline basedpyright",
        "uv run --offline pytest -q --tb=short",
        "TANKERKOENIG_API_KEY: ${{ secrets.TANKERKOENIG_API_KEY }}",
        "EIA_API_KEY: ${{ secrets.EIA_API_KEY }}",
        "OPINET_API_KEY: ${{ secrets.OPINET_API_KEY }}",
        "CNE_API_TOKEN: ${{ secrets.CNE_API_TOKEN }}",
        "cp state/prices.lock.json dist/prices.lock.json",
        "fetch_rc=0",
        "ets2-realism fetch --lock-path dist/prices.lock.json --json > dist/fetch_summary.json "
        "|| fetch_rc=$?",
        "if [ ! -s dist/fetch_summary.json ]; then",
        "delegating anomaly evaluation to publish gate",
        "ets2-realism publish format-summary --mode step-summary "
        '--fetch-summary dist/fetch_summary.json --out "$GITHUB_STEP_SUMMARY" --append',
        "gh release download snapshots-latest",
        "--previous-snapshots-dir /tmp/prev-snapshots",
        "--prices-lock dist/prices.lock.json",
        "--changelogs-dir dist/changelogs",
        "ets2-realism publish release",
        "ets2-realism publish format-summary --mode github-output "
        '--release-summary dist/release_summary.json --out "$GITHUB_OUTPUT" --append',
        "ets2-realism validate workshop dist/workshop/summer --json > dist/validation-summer.json",
        "ets2-realism validate workshop dist/workshop/winter --json > dist/validation-winter.json",
        "ets2-realism validate local dist/local/ETS2_Country_Realism_Core_Summer.zip",
        "ets2-realism validate local dist/local/ETS2_Country_Realism_Core_Winter.zip",
        "ets2-realism audit taint",
        "ets2-realism registry snapshot-verify "
        "dist/snapshots/realism-snapshot-summer.json "
        "--checksums dist/snapshots/SHA256SUMS.txt --expected-edition summer",
        "ets2-realism registry snapshot-verify "
        "dist/snapshots/realism-snapshot-winter.json "
        "--checksums dist/snapshots/SHA256SUMS.txt --expected-edition winter",
        "ets2-realism publish gate",
        "--allow-core-anomalies",
        "--out dist/gate_report.json",
        "name: phase-a-release-bundle",
        "dist/changelogs",
        "dist/prices.lock.json",
        "dist/validation-summer.json",
        "dist/validation-winter.json",
        "dist/gate_report.json",
    )
    for fragment in required_build_fragments:
        assert fragment in build_block, f"Missing build-and-validate fragment: {fragment!r}"

    # Online fetch MUST precede publish release, which MUST precede publish gate & bundle upload
    assert build_block.index("ets2-realism fetch") < build_block.index(
        "ets2-realism publish release"
    )
    assert build_block.index("ets2-realism publish release") < build_block.index(
        "ets2-realism publish gate"
    )
    assert build_block.index("ets2-realism publish gate") < build_block.index(
        "name: phase-a-release-bundle"
    )

    # All uploaded paths in phase-a-release-bundle stay under dist/ (consistent prefix)
    upload_tail = build_block[build_block.index("name: phase-a-release-bundle") :]
    assert "CHANGELOG_SUMMER.md" not in upload_tail
    assert "CHANGELOG_WINTER.md" not in upload_tail


def test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining() -> None:
    """Verify isolated Summer->Winter SteamCMD jobs, opt-in gate, step-scoped secrets, & safety."""
    text = WORKFLOW_PATH.read_text("utf-8")
    summer_block = _extract_job_block(text, "publish-workshop-summer")
    winter_block = _extract_job_block(text, "publish-workshop-winter")

    # D-03: Sequential chaining with independent Winter continuation via !cancelled()
    assert "needs: [build-and-validate]" in summer_block
    assert "environment: workshop-summer" in summer_block
    assert "needs: [build-and-validate, publish-workshop-summer]" in winter_block
    assert "environment: workshop-winter" in winter_block
    assert "!cancelled()" in winter_block
    assert "needs.build-and-validate.result == 'success'" in winter_block

    for edition, block in (("summer", summer_block), ("winter", winter_block)):
        # D-01 / D-14 / D-15: Consistent opt-in Cloud Phase B + gate + edition targeting
        assert "vars.ENABLE_CLOUD_PHASE_B == 'true'" in block
        assert "needs.build-and-validate.outputs.gate_allowed == 'true'" in block
        assert f"needs.build-and-validate.outputs.target_edition == '{edition}'" in block
        assert f"needs.build-and-validate.outputs.{edition}_changed == 'true'" in block
        assert "needs.build-and-validate.outputs.force_publish_override == 'true'" in block

        # T-14-13: Read-only checkout and zero write permissions in SteamCMD jobs
        assert "persist-credentials: false" in block
        for forbidden_perm in ("contents: write", "pull-requests: write", "issues: write"):
            assert forbidden_perm not in block, (
                f"SteamCMD job publish-workshop-{edition} must not grant {forbidden_perm!r}"
            )

        # T-14-12: Secrets MUST be step-scoped (never exposed at job-level env:)
        job_header = block[: block.index("    steps:")]
        assert "STEAM_" not in job_header, (
            f"publish-workshop-{edition} must not declare STEAM_* secrets at job level"
        )
        assert "secrets.STEAM" not in job_header

        for required_secret_mapping in (
            "STEAM_ITEM_ID: ${{ secrets.STEAM_ITEM_ID }}",
            "STEAM_USERNAME: ${{ secrets.STEAM_USERNAME }}",
            "STEAM_PASSWORD: ${{ secrets.STEAM_PASSWORD }}",
            "STEAM_SHARED_SECRET: ${{ secrets.STEAM_SHARED_SECRET }}",
            "STEAM_CONFIG_VDF: ${{ secrets.STEAM_CONFIG_VDF }}",
            "WORKSHOP_LAYOUT: ${{ vars.WORKSHOP_LAYOUT || 'dir' }}",
            "STEAM_AUTH_MODE: ${{ vars.STEAM_AUTH_MODE || 'totp' }}",
        ):
            assert required_secret_mapping in block, (
                f"Missing env mapping {required_secret_mapping!r} in publish-workshop-{edition}"
            )

        # D-15 / WR-04: SteamCMD install & upload gated on non-dry-run + master/schedule
        assert (
            block.count(
                "if: needs.build-and-validate.outputs.effective_dry_run != 'true' && "
                "(github.event_name == 'schedule' || github.ref == 'refs/heads/master')"
            )
            >= 2
        )
        assert "lib32gcc-s1" in block
        assert "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz" in block
        assert (
            "curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "
            '"$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" '
            '"https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"'
        ) in block
        assert "--release-summary dist/release_summary.json" in block
        assert f"--receipt-out dist/receipts/{edition}-receipt.json" in block
        assert f"dist/workshop/{edition}" in block

        # Strict step ordering inside each publish job
        ordered_markers = (
            "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093",
            f"ets2-realism validate workshop dist/workshop/{edition}",
            f"ets2-realism audit taint --package dist/workshop/{edition}",
            "ets2-realism publish steamcmd-prep",
            "steamcmd_linux.tar.gz",
            "ets2-realism publish steamcmd-run",
            "ets2-realism publish format-summary",
            "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
        )
        positions = [block.index(marker) for marker in ordered_markers]
        assert positions == sorted(positions), (
            f"Step ordering violated in publish-workshop-{edition}"
        )

        # T-14-12: Receipt upload must upload ONLY dist/receipts/{edition}-receipt.json
        assert block.count("if: always()") >= 2
        assert "--mode receipt-summary" in block
        receipt_upload_tail = block[block.index("actions/upload-artifact@") :]
        assert f"name: workshop-receipt-{edition}" in receipt_upload_tail
        assert f"dist/receipts/{edition}-receipt.json" in receipt_upload_tail
        for forbidden_upload_token in ("$RUNNER_TEMP", "workshop.vdf", "workshop-stage", "Steam"):
            assert forbidden_upload_token not in receipt_upload_tail, (
                f"Receipt upload in publish-workshop-{edition} must not expose "
                f"{forbidden_upload_token!r}"
            )

    # T-14-14: Global prohibition of third-party SteamCMD/PR/issue Actions, Docker, & log leaks
    lower_text = text.lower()
    for forbidden_global in (
        "peter-evans/create-pull-request",
        "create-pull-request@",
        "actions/github-script",
        "jasonetco/create-an-issue",
        "buildalon",
        "m00nl1ght",
        "game-ci",
        "docker ",
        "docker://",
        "set -x",
        "steam/logs",
        "~/steam",
        "--force-with-lease",
    ):
        assert forbidden_global not in lower_text, (
            f"Forbidden token {forbidden_global!r} found in phase-a-release.yml"
        )
    assert re.search(r"^\s*container\s*:", text, re.MULTILINE) is None
    assert re.search(r"(?<![A-Za-z0-9_/$])steamcmd/steamcmd(?::|\s|$)", lower_text) is None


def test_phase_a_workflow_job4_finalize_release_reconciliation_pr_and_alert_issue() -> None:
    """Verify Job 4 finalize-release isolation, gate-guarded ledger, PR, and alert lifecycle."""
    text = WORKFLOW_PATH.read_text("utf-8")
    finalize_block = _extract_job_block(text, "finalize-release")

    # T-14-12: Zero Steam secrets, environments, or steamcmd inside finalize-release
    finalize_lower = finalize_block.lower()
    for forbidden_in_finalize in (
        "environment:",
        "steam_",
        "secrets.steam",
        "steamcmd",
    ):
        assert forbidden_in_finalize not in finalize_lower, (
            f"Secret-isolation violation in finalize-release: found {forbidden_in_finalize!r}"
        )

    # Needs, !cancelled(), dry-run skip, and job-scoped write permissions (D-09..D-15, T-14-13)
    required_finalize_fragments = (
        "needs: [build-and-validate, publish-workshop-summer, publish-workshop-winter]",
        "!cancelled()",
        "needs.build-and-validate.result == 'success'",
        "needs.build-and-validate.outputs.effective_dry_run != 'true'",
        "contents: write",
        "pull-requests: write",
        "issues: write",
        "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093",
        "name: phase-a-release-bundle",
        "pattern: workshop-receipt-*",
        "merge-multiple: true",
        "path: dist/receipts",
        'TAG="snapshots-latest"',
        'gh api "repos/${GITHUB_REPOSITORY}/releases/tags/${TAG}" --silent',
        'elif grep -q "HTTP 404" "$API_ERR"; then',
        'gh release upload "$TAG" "${ASSETS[@]}" --clobber',
        'gh release create "$TAG" "${ASSETS[@]}"',
        "cp dist/prices.lock.json state/prices.lock.json",
        'if [ "${GATE_ALLOWED:-false}" != "true" ]; then',
        "ets2-realism publish finalize-ledger",
        "--write-state",
        "--phase-a-handoff",
        "--changelogs-in-dir dist/changelogs",
        "--changelogs-out-dir .",
        "--out dist/finalization_report.json",
        "github-actions[bot]",
        "for f in state/published.json state/prices.lock.json "
        "CHANGELOG_SUMMER.md CHANGELOG_WINTER.md; do",
        "git push --force origin HEAD:release/phase-a-weekly",
        "--mode pr-body",
        "--out dist/pr_body.md",
        "--gate-report dist/gate_report.json",
        "--finalization-report dist/finalization_report.json",
        "--cloud-phase-b",
        "gh pr list",
        "gh pr edit",
        "gh pr create",
        "--body-file dist/pr_body.md",
        "--mode alert-issue",
        "--max-chars 58000",
        "--summer-job-result",
        "--winter-job-result",
        "gh label create workshop-publish-alert",
        "gh issue list",
        "gh issue edit",
        "gh issue create",
        'gh issue close "$EXISTING_ISSUE"',
        "needs.build-and-validate.outputs.target_edition == 'all'",
    )
    for fragment in required_finalize_fragments:
        assert fragment in finalize_block, f"Missing finalize-release fragment: {fragment!r}"

    # Must NOT mask 401/403/5xx API errors via bare `if gh release view`
    assert 'if gh release view "$TAG"' not in finalize_block

    # WR-04: All 4 mutating finalize-release steps (snapshots, PR, alert upsert, alert close)
    # enforce github.event_name == 'schedule' || github.ref == 'refs/heads/master'
    assert (
        finalize_block.count("github.event_name == 'schedule' || github.ref == 'refs/heads/master'")
        >= 4
    )

    # WR-05: PR body step forwards job results and 58,000-char cap to publish format-summary
    pr_step_slice = finalize_block[
        finalize_block.index("Create or update persistent Release PR") : finalize_block.index(
            "Upsert deduplicated workshop-publish-alert"
        )
    ]
    assert 'pr_args+=(--summer-job-result "$SUMMER_JOB_RESULT")' in pr_step_slice
    assert 'pr_args+=(--winter-job-result "$WINTER_JOB_RESULT")' in pr_step_slice
    assert "--max-chars 58000" in pr_step_slice

    # D-11: Gate guard MUST precede `publish finalize-ledger` so gate-blocked runs NEVER
    # advance state/published.json (including snapshot_sha256) regardless of cloud_phase_b_enabled
    gate_guard_pos = finalize_block.index('if [ "${GATE_ALLOWED:-false}" != "true" ]; then')
    finalize_cmd_pos = finalize_block.index("ets2-realism publish finalize-ledger")
    assert gate_guard_pos < finalize_cmd_pos

    # T-14-11: Zero ${{ }} interpolation or inline Python inside any run: block of phase-a-release
    run_blocks = _extract_run_blocks(text)
    assert len(run_blocks) >= 16
    for block in run_blocks:
        assert "${{" not in block, f"Unsafe GitHub Actions expression inside run: block:\n{block}"
    assert _extract_embedded_python_snippets(run_blocks) == []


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
    assert (
        "curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "
        '"$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" '
        '"https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"'
    ) in publish_block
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

    # Required local-first + Phase 14 local-sync/Task Scheduler + opt-in Cloud Phase B + spike
    required_tokens = (
        "phase-a-release-bundle",
        "421800",
        "publish gate",
        "steamcmd-prep",
        "steamcmd-run",
        "finalize-ledger",
        "local-sync",
        "cached_login",
        "local_workshop_sync.ps1",
        "local_workshop_sync.cmd",
        "local_workshop_sync.local.json",
        "Task Scheduler",
        "Start in",
        "SYSTEM",
        "-NoPause",
        "ENABLE_CLOUD_PHASE_B",
        "workshop-summer",
        "workshop-winter",
        "workshop-publish-alert",
        "force_publish_override",
        "dry_run",
        "target_edition",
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

    # WR-03: PowerShell Task Scheduler snippet must stay Windows PowerShell 5.1 compatible (no `?.`)
    ps_blocks = re.findall(r"```powershell\n(.*?)```", text, re.DOTALL)
    assert ps_blocks, "Expected PowerShell snippets in docs/WORKSHOP_PUBLISHING.md"
    for ps_block in ps_blocks:
        assert "?." not in ps_block, (
            "PowerShell snippet in docs/WORKSHOP_PUBLISHING.md uses PowerShell 7-only `?.` syntax"
        )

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


def test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam() -> None:
    """Verify warn-only --smoke-probe forwarding and alert-issue isolation (D-16, D-17)."""
    phase_a_text = WORKFLOW_PATH.read_text("utf-8")
    spike_text = WORKSHOP_SPIKE_WORKFLOW_PATH.read_text("utf-8")

    # D-17 / T-16-12 / T-16-13: Both Cloud Phase B jobs forward warn-only --smoke-probe
    for job_name in ("publish-workshop-summer", "publish-workshop-winter"):
        job_block = _extract_job_block(phase_a_text, job_name)
        steamcmd_run_blocks = [
            block
            for block in _extract_run_blocks(job_block)
            if "ets2-realism publish steamcmd-run" in block
        ]
        assert len(steamcmd_run_blocks) == 1, (
            f"Expected one publish steamcmd-run step in {job_name!r}"
        )
        assert "--smoke-probe" in steamcmd_run_blocks[0], (
            f"{job_name!r} must forward warn-only --smoke-probe to publish steamcmd-run"
        )
        assert "--strict-smoke-probe" not in job_block, (
            f"{job_name!r} must NOT pass --strict-smoke-probe (warn-only per D-17)"
        )
        assert "STEAM_WEB_API_KEY" not in job_block, (
            f"{job_name!r} must NOT reference STEAM_WEB_API_KEY (T-16-13)"
        )

    # D-17 / T-16-12 / T-16-13: Hidden-item spike job forwards warn-only --smoke-probe
    sandbox_block = _extract_job_block(spike_text, "publish-sandbox")
    sandbox_steamcmd_blocks = [
        block
        for block in _extract_run_blocks(sandbox_block)
        if "ets2-realism publish steamcmd-run" in block
    ]
    assert len(sandbox_steamcmd_blocks) == 1, (
        "Expected one publish steamcmd-run step in 'publish-sandbox'"
    )
    assert "--smoke-probe" in sandbox_steamcmd_blocks[0], (
        "'publish-sandbox' must forward warn-only --smoke-probe to publish steamcmd-run"
    )
    assert "--strict-smoke-probe" not in sandbox_block, (
        "'publish-sandbox' must NOT pass --strict-smoke-probe (warn-only per D-17)"
    )
    assert "STEAM_WEB_API_KEY" not in sandbox_block, (
        "'publish-sandbox' must NOT reference STEAM_WEB_API_KEY (T-16-13)"
    )
    assert "STEAM_WEB_API_KEY" not in phase_a_text
    assert "STEAM_WEB_API_KEY" not in spike_text

    # D-16: finalize-release alert-issue gating stays strictly bound to hard failures
    finalize_block = _extract_job_block(phase_a_text, "finalize-release")
    upsert_start = finalize_block.index(
        "- name: Upsert deduplicated workshop-publish-alert GitHub Issue on failure"
    )
    upsert_env = finalize_block.index("env:", upsert_start)
    upsert_if_slice = finalize_block[upsert_start:upsert_env]
    for required_gate in (
        "needs.build-and-validate.outputs.gate_allowed != 'true'",
        "needs.publish-workshop-summer.result == 'failure'",
        "needs.publish-workshop-winter.result == 'failure'",
    ):
        assert required_gate in upsert_if_slice, (
            f"Missing hard-failure alert trigger {required_gate!r} in finalize-release"
        )
    assert "smoke_probe" not in upsert_if_slice.lower()
    assert "smoke-probe" not in upsert_if_slice.lower()

    close_start = finalize_block.index(
        "- name: Close deduplicated workshop-publish-alert GitHub Issue on clean unfiltered run"
    )
    close_env = finalize_block.index("env:", close_start)
    close_if_slice = finalize_block[close_start:close_env]
    assert "smoke_probe" not in close_if_slice.lower()
    assert "smoke-probe" not in close_if_slice.lower()


def test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard() -> None:
    """Enforce uniform Python 3.14 rollout across all workflows and ci.yml compat-py312 (D-01)."""
    uniform_py314_workflows: tuple[tuple[Path, tuple[str, ...]], ...] = (
        (
            WORKFLOW_PATH,
            (
                "build-and-validate",
                "publish-workshop-summer",
                "publish-workshop-winter",
                "finalize-release",
            ),
        ),
        (
            OSM_AUDIT_WORKFLOW_PATH,
            ("osm-speed-audit",),
        ),
        (
            WORKSHOP_SPIKE_WORKFLOW_PATH,
            ("build-and-validate", "publish-sandbox"),
        ),
    )

    for wf_path, job_names in uniform_py314_workflows:
        wf_text = wf_path.read_text("utf-8")
        assert "3.12" not in wf_text, (
            f"Found leaked Python 3.12 reference in {wf_path.name}; all jobs must pin Python 3.14"
        )
        for job_name in job_names:
            job_block = _extract_job_block(wf_text, job_name)
            assert 'python-version: "3.14"' in job_block, (
                f'Job {job_name!r} in {wf_path.name} must pin python-version: "3.14"'
            )
            assert 'UV_PYTHON: "3.14"' in job_block, (
                f'Job {job_name!r} in {wf_path.name} must set UV_PYTHON: "3.14"'
            )

    ci_text = CI_WORKFLOW_PATH.read_text("utf-8")
    quality_block = _extract_job_block(ci_text, "quality")
    for required_quality in (
        'python-version: "3.14"',
        'UV_PYTHON: "3.14"',
        "COVERAGE_CORE: sysmon",
        "--cov-branch",
        "--cov-fail-under=85",
        '--python "$UV_PYTHON"',
    ):
        assert required_quality in quality_block, (
            f"Missing required Python 3.14 quality token {required_quality!r} in ci.yml"
        )
    assert "3.12" not in quality_block

    compat_block = _extract_job_block(ci_text, "compat-py312")
    for required_compat in (
        'python-version: "3.12"',
        'UV_PYTHON: "3.12"',
        '--python "$UV_PYTHON"',
    ):
        assert required_compat in compat_block, (
            f"Missing required Python 3.12 compat token {required_compat!r} in ci.yml compat-py312"
        )
    for forbidden_compat in ("--cov", "--cov-branch", "COVERAGE_CORE"):
        assert forbidden_compat not in compat_block, (
            f"Forbidden coverage token {forbidden_compat!r} in ci.yml compat-py312"
        )
