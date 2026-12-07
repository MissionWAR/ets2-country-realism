# Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs - Pattern Map

**Mapped:** 2026-12-07
**Files analyzed:** 18 (3 new, 15 modified)
**Analogs found:** 18 / 18

---

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/workflow_summary.py` | service (renderer) | transform, file-I/O | `src/ets2_realism/publish/changelog.py` | exact |
| `src/ets2_realism/audit/workflow_summary.py` | service (renderer) | transform, file-I/O | `src/ets2_realism/audit/osm_speeds.py` | exact |
| `src/ets2_realism/publish/__init__.py` | barrel (re-exports) | module-export | `src/ets2_realism/publish/__init__.py` (self) | exact |
| `src/ets2_realism/audit/__init__.py` | barrel (re-exports) | module-export | `src/ets2_realism/audit/__init__.py` (self) | exact |
| `src/ets2_realism/cli/publish_cmd.py` | controller (CLI) | request-response, file-I/O | `src/ets2_realism/cli/publish_cmd.py` (self) + `src/ets2_realism/cli/_common.py` | exact |
| `src/ets2_realism/cli/audit_cmd.py` | controller (CLI) | request-response, file-I/O | `src/ets2_realism/cli/audit_cmd.py` (self) + `src/ets2_realism/cli/fetch_cmd.py` | exact |
| `tests/test_workflow_summary.py` | test (unit + CLI) | transform, file-I/O | `tests/test_audit_osm_speeds.py` + `tests/test_publish_release.py` | exact |
| `.github/workflows/ci.yml` | config (CI workflow) | batch | `.github/workflows/ci.yml` (self) + `tests/test_wheel_packaging.py` | exact |
| `.github/workflows/phase-a-release.yml` | config (CI workflow) | batch | `.github/workflows/phase-a-release.yml` (self) | exact |
| `.github/workflows/osm-speed-audit.yml` | config (CI workflow) | batch | `.github/workflows/osm-speed-audit.yml` (self) | exact |
| `tests/test_publish_workflow.py` | test (contract) | file-I/O | `tests/test_publish_workflow.py` (self) | exact |
| `tests/test_cli_scaffold.py` | test (contract/AST) | file-I/O | `tests/test_cli_scaffold.py` (self) | exact |
| `.planning/config.json` | config (metadata) | file-I/O | `.planning/config.json` (self) | exact |
| `README.md` | docs | file-I/O | `README.md` (self) | exact |
| `CONTRIBUTING.md` | docs | file-I/O | `CONTRIBUTING.md` (self) | exact |
| `docs/USER_GUIDE.md` | docs | file-I/O | `docs/USER_GUIDE.md` (self) | exact |
| `docs/CLI_REFERENCE.md` | docs | file-I/O | `docs/CLI_REFERENCE.md` (self) + `src/ets2_realism/cli/*_cmd.py` | exact |
| `docs/ARCHITECTURE.md` | docs | file-I/O | `docs/ARCHITECTURE.md` (self) + `tests/test_cli_scaffold.py` | exact |

*All analog paths verified git-tracked via `git ls-files`.*

---

## Pattern Assignments

### `src/ets2_realism/publish/workflow_summary.py` (service, transform / file-I/O)

**Primary Analog:** `src/ets2_realism/publish/changelog.py`
**Logic Source to Migrate:** `.github/workflows/phase-a-release.yml` lines 64–146, 178–190, 280–355

**Imports & Quarantine Pattern** (`src/ets2_realism/publish/changelog.py` lines 1–23, `src/ets2_realism/publish/release.py` lines 5–11):
```python
"""Sanitized GitHub Actions workflow summary, PR body, and output renderers for Phase A."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Final, cast

from ets2_realism.normalize.currencies import EXTENDED_GLOBAL_CURRENCIES
from ets2_realism.publish.changelog import (
    _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD,
    _sanitize_markdown_inline,
)
from ets2_realism.publish.release import PhaseAReleaseSummary
```
*AST quarantine note:* `publish/` is forbidden from importing `fetch`, `merge`, `audit`, `httpx`, `openpyxl` (`tests/test_cli_scaffold.py:470`). Never import `ets2_realism.fetch` or `ets2_realism.audit`.

**Reusable Inline Sanitization & Extended-FX Rollup Pattern** (`src/ets2_realism/publish/changelog.py` lines 22, 62–75, 131–152, 180–198):
```python
_EXTENDED_FX_ALERT_ROLLUP_THRESHOLD: Final[int] = 5


def _sanitize_markdown_inline(text: str, *, max_len: int = _MAX_ALERT_DETAIL_LEN) -> str:
    """Collapse whitespace/newlines and neutralize backticks, HTML, pipes, and brackets."""
    collapsed = " ".join(text.split())
    escaped = (
        collapsed.replace("`", "'")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "\\|")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
    if len(escaped) > max_len:
        return escaped[:max_len].rstrip("\\")
    return escaped
```
Reuse `_sanitize_markdown_inline` directly from `ets2_realism.publish.changelog` instead of reimplementing `_sanitize()`.

**Core Rendering & Rollup Pattern to Preserve** (`.github/workflows/phase-a-release.yml` lines 83–145 & 284–353):
- `render_fetch_step_summary_markdown(fetch_data: Mapping[str, object]) -> str`:
  - Defensive dict extraction: accept `eu_tier1_feeds_succeeded` with fallback to legacy `tier1_feeds_succeeded` (same for `eu_tier1_feeds_failed` -> `tier1_feeds_failed`), `global_tier1_feeds_succeeded`, `global_tier1_feeds_failed`, `tier2_feeds_succeeded`, `tier2_feeds_failed`, `countries_updated`, `countries_fallback`, `alerts`.
  - Heading `### Phase A Fetch Summary`, subheading `#### Circuit-Breaker & Staleness Alerts` when any itemized/rolled-up/stale alert exists.
  - Roll up extended FX warnings when `len(ext_fx_warnings) > _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD` (`5`) into `- **[WARNING] \`extended_fx_alerts\` (\`extended_fx\`):** \`{n}\` extended global FX warning alerts ({breakdown}).`.
  - Roll up `code == "stale_tier3_curated"` into `- **[WARNING] \`stale_tier3_curated\` (\`tier3\`):** \`{n}\` Tier 3 curated baseline territories overdue (>180d).`.
  - Return UTF-8 LF string ending with `\n`.
- `render_release_pr_body_markdown(fetch_data: Mapping[str, object] | None) -> str`:
  - Always emits the 3-step `### Maintainer Handoff Checklist (Manual SCS Workshop Uploader — AppID 421800)` header block (`.github/workflows/phase-a-release.yml:284-291`).
  - When `fetch_data is not None`, appends `### Circuit-Breaker & Staleness Alerts` using the same shared alert-rendering helper (only heading level differs: `####` in step summary vs `###` in PR body).
  - Return UTF-8 LF string ending with `\n`.
- `render_release_github_outputs(summary: PhaseAReleaseSummary) -> str`:
  - Emits exact 6 keys (`.github/workflows/phase-a-release.yml:184-189`): `any_changed`, `snapshots_changed`, `summer_changed`, `winter_changed`, `changed_editions`, `force_run`.
  - Validate every single-line `key=value` pair has zero `\r` or `\n` (raising `ValueError`).
  - Return UTF-8 LF string ending with `\n`.

**Defensive JSON Loading Helper Pattern** (`src/ets2_realism/audit/osm_speeds.py` lines 437–441 for strict JSON object check + `PhaseAReleaseSummary.model_validate_json` for Pydantic validation):
```python
raw_obj: object = json.loads(path.read_text("utf-8"))
if not isinstance(raw_obj, dict):
    raise ValueError(f"Expected JSON object in {path}")
data = cast(dict[str, object], raw_obj)
```

---

### `src/ets2_realism/audit/workflow_summary.py` (service, transform / file-I/O)

**Primary Analog:** `src/ets2_realism/audit/osm_speeds.py`
**Logic Source to Migrate:** `.github/workflows/osm-speed-audit.yml` lines 64–80, 94–138, 149–161

**Imports & Quarantine Pattern** (`src/ets2_realism/audit/osm_speeds.py` lines 1–30):
```python
"""Sanitized GitHub Actions workflow summary, output, and issue-body renderers for OSM audit."""

from __future__ import annotations

from ets2_realism.audit.models import OsmSpeedAuditReport
from ets2_realism.audit.osm_speeds import (
    DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    _sanitize_markdown_inline,
    truncate_markdown_for_github_issue,
)
```
*AST quarantine note:* `audit/` is forbidden from importing `package`, `merge`, `publish`, `validate`, `openpyxl` (`tests/test_cli_scaffold.py:490-494`). Zero imports from `ets2_realism.publish`!

**Reusable Sanitization & Truncation Pattern** (`src/ets2_realism/audit/osm_speeds.py` lines 52, 112–125, 681–710):
```python
DEFAULT_GITHUB_ISSUE_MAX_CHARS: Final[int] = 58_000


def truncate_markdown_for_github_issue(
    markdown_text: str,
    *,
    max_chars: int = DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    artifact_name: str = "osm-speed-drift-report",
) -> str:
    """Truncate a Markdown report on a line boundary to stay safely below GitHub's 65,536 cap."""
    if max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars!r}")
    if len(markdown_text) <= max_chars:
        return markdown_text
    ...
```

**Core Rendering Functions to Implement** (`.github/workflows/osm-speed-audit.yml` lines 74–79, 115–137, 155–159):
- `render_osm_audit_github_outputs(report: OsmSpeedAuditReport) -> str`:
  - Emits exact 2 keys: `unacknowledged_drift_count={report.unacknowledged_drift_count}` and `acknowledged_difference_count={report.acknowledged_difference_count}` with newline/CR injection guard.
- `render_osm_audit_step_summary_markdown(report: OsmSpeedAuditReport, *, top_n: int = 30) -> str`:
  - Validate `top_n >= 0` (and reject `bool`), raising `ValueError`.
  - Emit heading `### Monthly OSM Speed-Limit Drift Audit Summary`, 3 stat bullets (`Countries Checked / Matched`, `Unacknowledged Drift Findings`, `Acknowledged Statutory Differences`), and if `report.unacknowledged_drifts` and `top_n > 0`, subheading `#### Top Unacknowledged Drift Items (verify against official statutes)` + sanitized bullet per item up to `report.unacknowledged_drifts[:top_n]`.
  - Note: Check `if report.unacknowledged_drifts and top_n > 0:` (or omit items cleanly when `top_n == 0`).
- `render_osm_audit_issue_body(markdown_text: str, *, max_chars: int = DEFAULT_GITHUB_ISSUE_MAX_CHARS, artifact_name: str = "osm-speed-drift-report") -> str`:
  - Delegates directly to `truncate_markdown_for_github_issue(markdown_text, max_chars=max_chars, artifact_name=artifact_name)` (sanitizing/validating `artifact_name` if appropriate and ensuring trailing `\n` / LF normalization if needed).

---

### `src/ets2_realism/publish/__init__.py` (barrel, module-export)

**Analog:** `src/ets2_realism/publish/__init__.py` (self, lines 1–35)

**Re-Export Pattern** (`src/ets2_realism/publish/__init__.py` lines 16–35):
```python
from ets2_realism.publish.release import (
    EditionReleaseResult,
    PhaseAReleaseSummary,
    run_phase_a_release,
)
from ets2_realism.publish.workflow_summary import (
    render_fetch_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
)
```
Add all 3 new function names alphabetically to `__all__` (matching `ruff` `RUF022` / sorted convention in lines 22–35).

---

### `src/ets2_realism/audit/__init__.py` (barrel, module-export)

**Analog:** `src/ets2_realism/audit/__init__.py` (self, lines 1–85)

**Re-Export Pattern** (`src/ets2_realism/audit/__init__.py` lines 43–85):
```python
from ets2_realism.audit.workflow_summary import (
    render_osm_audit_github_outputs,
    render_osm_audit_issue_body,
    render_osm_audit_step_summary_markdown,
)
```
Add all 3 new function names alphabetically to `__all__` (lines 49–85).

---

### `src/ets2_realism/cli/publish_cmd.py` (controller, request-response / file-I/O)

**Analog:** `src/ets2_realism/cli/publish_cmd.py` (self, lines 13–194) + `src/ets2_realism/cli/_common.py` (lines 45–63)

**Imports & Atomic Write Pattern** (`src/ets2_realism/cli/publish_cmd.py` lines 13–22, `src/ets2_realism/cli/_common.py` lines 45–63):
```python
from ets2_realism.cli._common import (
    _make_help_handler,
    _parse_iso_date_arg,
    _SubparsersRegistrar,
    _write_bytes_atomic,
    add_author_arg,
    add_json_arg,
    add_prices_lock_arg,
    add_registry_path_args,
)
from ets2_realism.publish import (
    PhaseAReleaseSummary,
    render_fetch_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
    run_phase_a_release,
)
```

**Namespace Extraction & Error Handling Pattern** (`src/ets2_realism/cli/publish_cmd.py` lines 30–51, 85–87):
```python
def _handle_publish_format_summary(args: argparse.Namespace) -> int:
    mode = cast(str, args.mode)
    fetch_summary_path = cast(Path, args.fetch_summary)
    release_summary_path = cast(Path, args.release_summary)
    out_path = cast(Path | None, args.out)
    append = cast(bool, args.append)

    if append and out_path is None:
        print("error: --append requires --out", file=sys.stderr)
        return 1
    try:
        ...
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish format-summary failed: {exc}", file=sys.stderr)
        return 1
```

**Subparser Registration Pattern** (`src/ets2_realism/cli/publish_cmd.py` lines 125–192):
Add `publish_format_summary = publish_subparsers.add_parser("format-summary", help=...)` with:
- `--mode` (`choices=("step-summary", "pr-body", "github-output")`, `required=True`)
- `--fetch-summary` (`type=Path`, `default=Path("dist/fetch_summary.json")`)
- `--release-summary` (`type=Path`, `default=Path("dist/release_summary.json")`)
- `--out` (`type=Path`, `default=None`)
- `--append` (`action="store_true"`)
- `publish_format_summary.set_defaults(handler=_handle_publish_format_summary)`

**Output Dispatch Pattern** (Decision D-03; can be a shared helper `_emit_text_output(text: str, *, out_path: Path | None, append: bool) -> None` in `src/ets2_realism/cli/_common.py`!):
- Ensure `text` ends with `"\n"` and uses LF line endings (`\r\n` -> `\n` if needed; UTF-8 no-BOM).
- If `out_path is None`: `sys.stdout.write(text)`
- If `out_path is not None` and not `append`: `_write_bytes_atomic(out_path, text.encode("utf-8"))`
- If `out_path is not None` and `append`:
  ```python
  out_path.parent.mkdir(parents=True, exist_ok=True)
  with out_path.open("a", encoding="utf-8", newline="\n") as fh:
      fh.write(text)
  ```
  *Note:* Sharing `_emit_text_output` in `src/ets2_realism/cli/_common.py` keeps both `publish_cmd.py` and `audit_cmd.py` DRY with zero AST impact (`_common.py` is already imported by both).

---

### `src/ets2_realism/cli/audit_cmd.py` (controller, request-response / file-I/O)

**Analog:** `src/ets2_realism/cli/audit_cmd.py` (self, lines 18–100, 156–256) + `src/ets2_realism/cli/fetch_cmd.py` (lines 47–52 for integer bounds validation)

**Imports Pattern** (`src/ets2_realism/cli/audit_cmd.py` lines 18–31):
```python
from ets2_realism.audit import (
    DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    DEFAULT_WESTNORDOST_RULES_URL,
    OsmSpeedAuditReport,
    render_osm_audit_github_outputs,
    render_osm_audit_issue_body,
    render_osm_audit_step_summary_markdown,
    render_osm_speed_drift_markdown,
    run_osm_speed_audit,
    scan_repo_and_artifacts_for_taint,
    serialize_audit_report_bytes,
)
```
*Quarantine invariant:* `src/ets2_realism/cli/audit_cmd.py` MUST remain the SOLE module outside `src/ets2_realism/audit/` importing `ets2_realism.audit` (`tests/test_cli_scaffold.py:545-569`).

**Bounds Validation Pattern** (`src/ets2_realism/cli/fetch_cmd.py` lines 47–52):
```python
    if isinstance(max_chars, bool) or max_chars <= 0:
        print(f"error: --max-chars must be > 0, got {max_chars!r}", file=sys.stderr)
        return 1
    if isinstance(top_n, bool) or top_n < 0:
        print(f"error: --top-n must be >= 0, got {top_n!r}", file=sys.stderr)
        return 1
```

**Subparser Registration Pattern** (`src/ets2_realism/cli/audit_cmd.py` lines 227–256):
Add `audit_format_summary = audit_subparsers.add_parser("format-summary", help=...)` with:
- `--mode` (`choices=("step-summary", "issue-body", "github-output")`, `required=True`)
- `--report-json` (`type=Path`, `default=Path("dist/audit/osm_speed_drift_report.json")`)
- `--report-md` (`type=Path`, `default=Path("dist/audit/osm_speed_drift_report.md")`)
- `--max-chars` (`type=int`, `default=DEFAULT_GITHUB_ISSUE_MAX_CHARS`)
- `--artifact-name` (`type=str`, `default="osm-speed-drift-report"`)
- `--top-n` (`type=int`, `default=30`)
- `--out` (`type=Path`, `default=None`)
- `--append` (`action="store_true"`)
- `audit_format_summary.set_defaults(handler=_handle_audit_format_summary)`

---

### `tests/test_workflow_summary.py` (test, unit + CLI)

**Analogs:** `tests/test_audit_osm_speeds.py` (lines 675–756) + `tests/test_publish_release.py` (lines 1–100)

**Imports & Strict Typing Pattern** (`tests/test_audit_osm_speeds.py` lines 1–33, `tests/test_publish_release.py` lines 1–31):
```python
"""Unit and CLI tests for quarantined publish and audit workflow summary helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ets2_realism.audit import (
    OsmSpeedAuditReport,
    SpeedDriftFinding,
    render_osm_audit_github_outputs,
    render_osm_audit_issue_body,
    render_osm_audit_step_summary_markdown,
)
from ets2_realism.cli import main
from ets2_realism.publish import (
    EditionReleaseResult,
    PhaseAReleaseSummary,
    render_fetch_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
)
```

**CLI Invocation & `capsys` Error Assertion Pattern** (`tests/test_audit_osm_speeds.py` lines 675–705):
```python
def test_cli_publish_format_summary_missing_file_fails_fast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rc = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "step-summary",
            "--fetch-summary",
            str(tmp_path / "missing.json"),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 1
    assert "error:" in cap.err
```

**UTF-8 No-BOM LF & Markdown Injection Assertion Pattern** (`tests/test_publish_release.py` lines 51–54, `tests/test_audit_osm_speeds.py` lines 712–755):
```python
raw = out_file.read_bytes()
assert not raw.startswith(b"\xef\xbb\xbf")
assert b"\r" not in raw
assert raw.endswith(b"\n")
# Neutralized injection payloads:
assert "<script>" not in rendered
assert "&lt;script&gt;" in rendered
assert "![px](" not in rendered
assert "!\\[px\\](" in rendered
assert "[click](" not in rendered
assert "\\[click\\](" in rendered
```
*Test matrix to cover (D-09):* all 6 CLI modes (`publish`: `step-summary`, `pr-body`, `github-output`; `audit`: `step-summary`, `issue-body`, `github-output`), legacy `tier1_feeds_*` fallback keys, corrupt/non-object JSON rejection, Markdown injection neutralization (`<script>`, `![img](...)`, `[link](...)`, `|`, `` ` ``), `GITHUB_OUTPUT` embedded `\n`/`\r` rejection, >5 `extended_fx_alerts` rollup (vs <=5 itemized), `stale_tier3_curated` rollup, missing `fetch_summary.json` graceful fallback in `pr-body` vs fail-fast in other 5 modes, `--out` atomic overwrite vs `--append` preserving inode/prior content, `--append` without `--out` exit `1`, `--max-chars <= 0` / `--top-n < 0` exit `1`, and 58,000-char line-boundary truncation.

---

### `.github/workflows/ci.yml` (config, CI workflow)

**Analog:** `.github/workflows/ci.yml` (self, lines 1–40) + `tests/test_wheel_packaging.py` (lines 337–406 for smoke command matrix)

**Current Structure to Upgrade** (`.github/workflows/ci.yml` lines 17–40):
```yaml
    steps:
      - name: Checkout repository
        uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
        with:
          persist-credentials: false

      - name: Set up uv and Python 3.12
        uses: astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5
        with:
          enable-cache: true
          python-version: "3.12"
```
*Key additions per D-05, D-06, D-07, D-08:*
- `COVERAGE_CORE: sysmon` + `uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`
- Explicit standalone `uv run --offline ets2-realism audit taint` step
- Offline wheel build (`uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`) + isolated `/tmp` `uv venv` / `uv pip install --offline` + `cd` outside `$GITHUB_WORKSPACE` running the 5 pure-CLI smoke commands (`--version`, `registry validate --json`, `package build --edition summer --out-dir out`, `validate local out/local/ETS2_Country_Realism_Core_Summer.zip`, `compose-local --season summer --modlist empty_modlist.txt --mod-dir empty_mod --dry-run --json`) with `trap 'rm -rf "$TMP_SMOKE_DIR"' EXIT` and **zero inline Python** and **zero `${{ ... }}` in `run:` blocks**.

---

### `.github/workflows/phase-a-release.yml` (config, CI workflow)

**Analog:** `.github/workflows/phase-a-release.yml` (self, lines 30–362)

**Replacement Pattern** (from `v1.1-REFACTOR-CI.md` lines 419–433):
- Pin `actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact` to 40-char commit SHAs with `# v4` / `# v5` comments. **Do NOT add `persist-credentials: false`** to `actions/checkout` (step at line 277 executes `git push --force origin HEAD:release/phase-a-weekly`).
- Keep `uv run --offline pytest -q --tb=short` (no `--cov`).
- Replace heredoc #1 (lines 64–146) with:
  ```bash
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ] && [ -f dist/fetch_summary.json ]; then
    uv run --offline ets2-realism publish format-summary --mode step-summary --fetch-summary dist/fetch_summary.json --out "$GITHUB_STEP_SUMMARY" --append
  fi
  ```
- Replace heredoc #2 (lines 178–190) with:
  ```bash
  uv run --offline ets2-realism publish format-summary --mode github-output --release-summary dist/release_summary.json --out "$GITHUB_OUTPUT" --append
  ```
- Replace heredoc #3 (lines 280–355) with:
  ```bash
  PR_BODY=$(uv run --offline ets2-realism publish format-summary --mode pr-body --fetch-summary dist/fetch_summary.json)
  ```

---

### `.github/workflows/osm-speed-audit.yml` (config, CI workflow)

**Analog:** `.github/workflows/osm-speed-audit.yml` (self, lines 36–200)

**Replacement Pattern** (from `v1.1-REFACTOR-CI.md` lines 455–469):
- Pin `actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact` to 40-char commit SHAs with `# v4` / `# v5` comments. Add `with: persist-credentials: false` to `actions/checkout` (read-only repo access; zero Git writes).
- Replace heredoc #1 (lines 64–80) with:
  ```bash
  uv run --offline ets2-realism audit format-summary --mode github-output --report-json dist/audit/osm_speed_drift_report.json --out "$GITHUB_OUTPUT" --append
  ```
- Replace heredoc #2 (lines 94–138) with:
  ```bash
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ] && [ -f dist/audit/osm_speed_drift_report.json ]; then
    uv run --offline ets2-realism audit format-summary --mode step-summary --report-json dist/audit/osm_speed_drift_report.json --out "$GITHUB_STEP_SUMMARY" --append
  fi
  ```
- Replace heredoc #3 (lines 149–161) with:
  ```bash
  uv run --offline ets2-realism audit format-summary --mode issue-body --report-md dist/audit/osm_speed_drift_report.md --max-chars 58000 --artifact-name osm-speed-drift-report --out "$ISSUE_BODY_FILE"
  ```

---

### `tests/test_publish_workflow.py` (test, contract)

**Analog:** `tests/test_publish_workflow.py` (self, lines 15–46, 84–118, 161–222, 277–394)

**Existing Extractor Helpers to Extend** (`tests/test_publish_workflow.py` lines 161–176):
```python
def _extract_embedded_python_snippets(run_blocks: list[str]) -> list[str]:
    """Extract embedded heredoc and ``python -c`` snippets from workflow ``run:`` blocks."""
    snippets: list[str] = []
    heredoc_re = re.compile(
        r"python(?:3)?\s+-\s+<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?\s*\n"
        r"(.*?)\n[ \t]*\1(?:\s|$)",
        re.DOTALL,
    )
    inline_c_re = re.compile(r"""python(?:3)?\s+-c\s+(?:'(.*?)'|"(.*?)")""", re.DOTALL)
```
*Contract updates (D-09):*
- Add universal workflow test scanning `sorted((REPO_ROOT / ".github" / "workflows").glob("*.y*ml"))`:
  - Assert UTF-8 no-BOM LF hygiene across all workflows.
  - Assert every `uses:` line matches `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}(?:\s+#.*)?$` (`_USES_LINE_RE` + `_PINNED_SHA_RE`).
  - Assert `_extract_embedded_python_snippets(_extract_run_blocks(text)) == []` across **all** workflows (replacing the old `len(snippets) >= 2` / `>= 3` / `>= 1` compile tests).
  - Assert zero `${{` inside `run:` blocks across all workflows.
  - Assert `persist-credentials: false` on `ci.yml` and `osm-speed-audit.yml` checkouts (and absent from `phase-a-release.yml`).
- Replace legacy `@v4`/`@v5` and `def _sanitize(` / `stale_tier3_curated` / `extended_fx_alerts` / `EXTENDED_GLOBAL_CURRENCIES` / `truncate_markdown_for_github_issue` / `snapshots_changed={str(summary...` checks with exact `ets2-realism publish format-summary` and `ets2-realism audit format-summary` CLI flag assertions and action repo prefix checks (`actions/checkout@`, `astral-sh/setup-uv@`, `actions/upload-artifact@`).

---

### `tests/test_cli_scaffold.py` (test, contract / AST)

**Analog:** `tests/test_cli_scaffold.py` (self, lines 340–365)

**Current `test_ci_workflow_configuration()` to Update** (`tests/test_cli_scaffold.py` lines 340–364):
```python
def test_ci_workflow_configuration() -> None:
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    ...
    required_fragments = (
        "permissions:",
        "contents: read",
        "persist-credentials: false",
        "ubuntu-latest",
        "timeout-minutes: 15",
        "actions/checkout@",
        "astral-sh/setup-uv@",
        "uv sync --locked",
        "uv run ruff check",
        "uv run ruff format --check",
        "uv run basedpyright",
        "COVERAGE_CORE: sysmon",
        'not live_network and not local_ets2 and not local_promods',
        "--cov=ets2_realism",
        "--cov-fail-under=85",
        "--no-cov-on-fail",
        "ets2-realism audit taint",
        "uv build --wheel --no-build-isolation --offline",
        ...
    )
```
Plus assert 40-char SHA regex on `ci.yml` `uses:` lines and presence of all 5 external-CWD smoke CLI commands. Note: `test_phase5_ast_dag_isolation_walls()` (lines 453–570) already scans `publish/` and `audit/` recursively (`rglob("*.py")`) and enforces `cli/audit_cmd.py` as the sole `ets2_realism.audit` importer — zero changes needed there; it automatically validates both new `workflow_summary.py` modules.

---

### `.planning/config.json` (config, metadata)

**Analog:** `.planning/config.json` (self, line 50)

**Exact Targeted Edit** (`.planning/config.json` lines 47–52):
```json
    "build_command": "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright",
    "test_command": "uv run --offline pytest -q --tb=short"
  },
  "project_code": "ETS2R",
  "phase_naming": "sequential",
```
Change `"project_code"` from `"ETS2V2"` to `"ETS2R"` only (D-11); preserve all other keys verbatim.

---

### Documentation Files (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`)

**Analogs:** Each file itself (preserving heading structure, Markdown tables, UTF-8 no-BOM LF hygiene) + live CLI parsers as ground truth:
- `src/ets2_realism/cli/__init__.py` (version via `pyproject.toml` = `1.1.0`, 9 subcommand groups)
- `src/ets2_realism/cli/fetch_cmd.py:149-157` (`--max-workers` 1..16, default `8`)
- `src/ets2_realism/cli/package_cmd.py:349-357,401-406` (`--anchor-year`, default current UTC year, bundled defaults)
- `src/ets2_realism/cli/compose_cmd.py:257-265` (`--anchor-year`, bundled defaults)
- `src/ets2_realism/cli/publish_cmd.py` & `audit_cmd.py` (new `format-summary` subcommands)
- `tests/test_cli_scaffold.py:453-596` (exact AST DAG walls incl. `paths.py` stdlib-only leaf, `cli/` top-of-DAG wall, `cli/audit_cmd.py` sole `audit/` importer, GPL-free `uv.lock` gate)

**Exact Stale Strings Found During Inspection (Must All Be Eliminated per D-11):**
- `docs/CLI_REFERENCE.md:5,65`: `0.1.0` -> `1.1.0`
- `docs/CLI_REFERENCE.md:122,123,146,158,361,367,591,592,593,600,601,604,709,710,711`: hardcoded `D:\SteamLibrary\...` / `D:\ETS2Data\...` workstation paths -> generic placeholders (`<ETS2_GAME_DIR>`, `<ETS2_MOD_DIR>`, etc.) + cross-platform auto-discovery description (`paths.py`)
- `docs/CLI_REFERENCE.md:208,305`: `--anchor-year` default `2026` -> `None` (current UTC year) + add `--anchor-year` to `package promods` and `compose-local` (noting strict `--snapshot` mutual exclusion)
- `docs/CLI_REFERENCE.md:181-183,209-211,297-301,344-349,392,409,441,444-447,487,550-553,632-634`: CWD-relative defaults (`data/laws`, etc.) -> `None` (bundled via `_ets2_realism_data` / `paths.py`)
- `docs/USER_GUIDE.md:73,131,326-330`: remove v1.0 "run from repository root" restriction and hardcoded `D:\ETS2Data\...` path; lead with standalone `uv tool install` / `pip install` / `.whl` install
- `docs/ARCHITECTURE.md:11,15,66,190`: `src/ets2_realism/cli.py` -> `src/ets2_realism/cli/` package (`cli/audit_cmd.py` sole `audit/` importer) + `paths.py` stdlib-only leaf, `_ets2_realism_data`, `sii/format.py`, `validate/_{manifest,contents}.py`, 5-stage `merge/compose.py`, 6-stage concurrent `fetch/pipeline.py` (`_HostLimitedTransport`, 5 active Tier 2 portals, open `fuel_prices_eu`, `excluded_providers` FX), `publish/workflow_summary.py`, `audit/workflow_summary.py`, SHA-pinned workflows, `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, and offline wheel build/smoke gate
- `README.md:51-61,160-169,181`: lead with standalone install (`uv tool install`, `pip install`, local `.whl`) + separate **From Source / Contributors** subsection; update Tier 2 portal list to 5 active portals; add `COVERAGE_CORE=sysmon` coverage command and offline wheel build/smoke commands
- `CONTRIBUTING.md:25,39-56,69,133`: document `COVERAGE_CORE=sysmon` `--cov=ets2_realism --cov-fail-under=85`, `live_network` marker & `tests/test_live_canaries.py`, automated `uv.lock` GPL-free gate, offline wheel build/smoke commands, and `cli/` / `workflow_summary.py` architecture

---

## Shared Patterns

### 1. AST DAG Quarantine & Strict Typing
**Source:** `tests/test_cli_scaffold.py` lines 453–596, `pyproject.toml` lines 63–77
**Apply to:** `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/audit/workflow_summary.py`, `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/audit_cmd.py`, `tests/test_workflow_summary.py`
- Every Python file starts with `from __future__ import annotations`.
- `basedpyright` runs in `typeCheckingMode = "strict"` across both `src` and `tests` (explicit `cast(...)` on `argparse.Namespace` attrs and `json.loads()` results; explicit return annotations on every function and test).
- `ruff` enforces `line-length = 100` and rules `E`, `F`, `I`, `UP`, `B`, `SIM`, `RUF`.
- Hard import boundaries: `publish/` NEVER imports `fetch`, `merge`, `audit`, `httpx`, `openpyxl`; `audit/` NEVER imports `package`, `merge`, `publish`, `validate`, `openpyxl`; ONLY `cli/audit_cmd.py` may import `ets2_realism.audit`.

### 2. Atomic `--out` vs Inode-Preserving `--append` Output Emission
**Source:** `src/ets2_realism/cli/_common.py` lines 45–63
**Apply to:** `src/ets2_realism/cli/_common.py` (optional shared helper), `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/audit_cmd.py`
```python
def _emit_text_output(text: str, *, out_path: Path | None, append: bool) -> None:
    normalized = text if text.endswith("\n") else f"{text}\n"
    if out_path is None:
        sys.stdout.write(normalized)
        return
    if append:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
        return
    _write_bytes_atomic(out_path, normalized.encode("utf-8"))
```
*Why:* `--out` without `--append` guarantees atomic no-BOM UTF-8 LF writes; `--out` with `--append` preserves runner-managed `$GITHUB_OUTPUT` / `$GITHUB_STEP_SUMMARY` file inodes instead of replacing them via `os.replace()`.

### 3. `GITHUB_OUTPUT` Single-Line Injection Guard
**Source:** Decision D-03 (new safety helper duplicated locally inside `publish/workflow_summary.py` and `audit/workflow_summary.py` to preserve the `publish/` <-> `audit/` quarantine wall)
**Apply to:** `render_release_github_outputs`, `render_osm_audit_github_outputs`
```python
def _format_github_output_line(key: str, value: str) -> str:
    if "\n" in key or "\r" in key or "=" in key or not key:
        raise ValueError(f"Invalid GITHUB_OUTPUT key: {key!r}")
    if "\n" in value or "\r" in value:
        raise ValueError(f"GITHUB_OUTPUT value for {key!r} must be single-line: {value!r}")
    return f"{key}={value}"
```

### 4. CLI Error Handling & Exit Codes
**Source:** `src/ets2_realism/cli/publish_cmd.py` lines 47–51, 85–87; `src/ets2_realism/cli/audit_cmd.py` lines 52–54, 83–85; `src/ets2_realism/cli/fetch_cmd.py` lines 40–52
**Apply to:** `_handle_publish_format_summary`, `_handle_audit_format_summary`
- Validate flag combinations (`--append` without `--out`) and numeric bounds (`--max-chars <= 0`, `--top-n < 0`, rejecting `bool`) before file I/O; print `f"error: ..."` to `sys.stderr` and return `1`.
- Wrap file reading, JSON/Pydantic parsing, rendering, and output writing in `except (OSError, ValueError, ValidationError) as exc:` -> `print(f"error: <subcmd> failed: {exc}", file=sys.stderr)` -> `return 1`.

### 5. GitHub Actions Supply-Chain & Shell Hygiene
**Source:** `tests/test_publish_workflow.py` lines 49–56, 152–176; `v1.1-REFACTOR-CI.md` lines 362–393
**Apply to:** `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`
- UTF-8 no-BOM, LF-only line endings.
- Every `uses:` pinned to verified 40-char lowercase hex SHA with `# vX` comment:
  - `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4` (re-verify against GitHub during execution if online)
  - `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5`
  - `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4`
- `persist-credentials: false` on read-only checkouts (`ci.yml`, `osm-speed-audit.yml`); omitted on `phase-a-release.yml`.
- Zero `${{ ... }}` expressions inside `run:` blocks; zero inline Python heredocs or `python -c`.

---

## No Analog Found

None — all 18 files in Phase 10 have exact tracked analogs in the codebase.

---

## Metadata

**Analog search scope:** `src/ets2_realism/publish/`, `src/ets2_realism/audit/`, `src/ets2_realism/cli/`, `.github/workflows/`, `tests/`, `docs/`, repo root (`README.md`, `CONTRIBUTING.md`, `pyproject.toml`), `.planning/config.json`
**Files scanned:** 21
**Pattern extraction date:** 2026-12-07
