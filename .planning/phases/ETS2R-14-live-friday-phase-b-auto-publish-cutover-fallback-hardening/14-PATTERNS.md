# Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening - Pattern Map

**Mapped:** 2026-12-21
**Files analyzed:** 20 (16 modified, 4 new)
**Analogs found:** 18 / 20 (2 new Windows launcher scripts have no PowerShell/batch analog; follow RESEARCH.md + clean-room hygiene contracts)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/ets2_realism/publish/gate.py` *(mod)* | service | transform / file-I/O | `src/ets2_realism/publish/gate.py` | exact |
| `src/ets2_realism/publish/steamcmd.py` *(mod)* | service | file-I/O / subprocess | `src/ets2_realism/publish/steamcmd.py` | exact |
| `src/ets2_realism/publish/ledger.py` *(mod)* | service / store | CRUD / file-I/O | `src/ets2_realism/publish/ledger.py` | exact |
| `src/ets2_realism/publish/workflow_summary.py` *(mod)* | utility / formatter | transform | `src/ets2_realism/publish/workflow_summary.py` + `src/ets2_realism/audit/workflow_summary.py` | exact |
| `src/ets2_realism/publish/local_sync.py` *(new)* | service / orchestrator | file-I/O / batch | `src/ets2_realism/publish/release.py` + `src/ets2_realism/publish/steamcmd.py` | role-match |
| `src/ets2_realism/publish/__init__.py` *(mod)* | config / barrel | static export | `src/ets2_realism/publish/__init__.py` | exact |
| `src/ets2_realism/cli/publish_cmd.py` *(mod)* | controller / CLI | request-response | `src/ets2_realism/cli/publish_cmd.py` + `src/ets2_realism/cli/_common.py` | exact |
| `.github/workflows/phase-a-release.yml` *(mod)* | config / CI workflow | event-driven / batch | `.github/workflows/workshop-spike.yml` + `.github/workflows/osm-speed-audit.yml` + `.github/workflows/phase-a-release.yml` | exact |
| `scripts/local_workshop_sync.ps1` *(new)* | script / launcher | batch / CLI wrapper | *No PowerShell analog* (hygiene: `scripts/generate_icons.py`) | none |
| `scripts/local_workshop_sync.cmd` *(new)* | script / wrapper | batch / CLI wrapper | *No batch analog* | none |
| `.gitignore` *(mod)* | config | static | `.gitignore` | exact |
| `tests/test_publish_gate.py` *(mod)* | test | unit / CLI | `tests/test_publish_gate.py` | exact |
| `tests/test_publish_steamcmd.py` *(mod)* | test | unit / CLI | `tests/test_publish_steamcmd.py` | exact |
| `tests/test_publish_ledger.py` *(mod)* | test | unit / CLI | `tests/test_publish_ledger.py` | exact |
| `tests/test_workflow_summary.py` *(mod)* | test | unit / CLI | `tests/test_workflow_summary.py` | exact |
| `tests/test_publish_workflow.py` *(mod)* | test | contract / static | `tests/test_publish_workflow.py` | exact |
| `tests/test_publish_local_sync.py` *(new)* | test | unit / CLI / contract | `tests/test_publish_steamcmd.py` + `tests/test_publish_gate.py` + `tests/test_publish_workflow.py` | role-match |
| `docs/WORKSHOP_PUBLISHING.md` *(mod)* | docs | static | `docs/WORKSHOP_PUBLISHING.md` | exact |
| `docs/CLI_REFERENCE.md` *(mod)* | docs | static | `docs/CLI_REFERENCE.md` | exact |
| `docs/ARCHITECTURE.md` *(mod)* | docs | static | `docs/ARCHITECTURE.md` | exact |

*(All existing analogs verified git-tracked via `git ls-files`. `.github/workflows/workshop-spike.yml` stays intact and dormant per `D-16`.)*

---

## Pattern Assignments

### `src/ets2_realism/publish/gate.py` (service, transform / file-I/O)

**Analog:** `src/ets2_realism/publish/gate.py` (in-place extension for `D-13` `allow_core_anomalies`)

**Strict Pydantic model pattern** (lines 48–75):
```python
class GateFinding(BaseModel):
    """Single blocking reason or informational warning emitted by the publish anomaly gate."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    code: str = Field(min_length=1)
    severity: GateFindingSeverity
    scope: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class AnomalyGateReport(BaseModel):
    """Structured verdict emitted by ``evaluate_publish_anomaly_gate()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    allow: bool
    exit_code: Literal[0, 2]
    max_core_fallbacks: int = Field(ge=0)
    core_runtime_fallback_count: int = Field(ge=0)
    core_runtime_fallback_iso2s: list[str] = Field(default_factory=list)
    core_seeded_fallback_iso2s: list[str] = Field(default_factory=list)
    eu_tier1_feeds_succeeded: int = Field(ge=0)
    validation_reports_checked: int = Field(ge=0)
    blocking_reasons: list[GateFinding] = Field(default_factory=list)
    informational_warnings: list[GateFinding] = Field(default_factory=list)
```
Extend `AnomalyGateReport` with defaulted fields (backward-compatible for existing callers/JSON tests):
- `allow_core_anomalies: bool = False`
- `overridden_anomaly_reasons: list[GateFinding] = Field(default_factory=list)`

**Core anomaly vs hard validator/taint split point** (lines 180–442):
- Lines 201–374 collect **Core fetch/price anomalies** (`fetch_run_failed`, `eu_core_tier1_total_outage`, `ec_wob_unrecovered_outage`, `_CORE_PRICE_BREAKER_CODES`, Core-36/Core-currency/pipeline `error` alerts, `core_fallback_threshold_exceeded`) -> route into `anomaly_findings: list[GateFinding]`.
- Lines 376–439 collect **hard non-overridable validator/taint blockers** (`missing_validation_reports`, every `ValidationReport` issue including `00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`, `validator_failed`, and `release_validation_failed`) -> route into `validator_findings: list[GateFinding]`.
- Lines 441–455 verdict composition:
```python
if allow_core_anomalies:
    overridden_anomaly_reasons = list(anomaly_findings)
    blocking_reasons = list(validator_findings)
else:
    overridden_anomaly_reasons = []
    blocking_reasons = [*anomaly_findings, *validator_findings]

allow = len(blocking_reasons) == 0
exit_code: Literal[0, 2] = GATE_EXIT_ALLOW if allow else GATE_EXIT_BLOCKED
```

**Path loader & serialization helpers** (lines 458–514):
- Thread `allow_core_anomalies: bool = False` into both `evaluate_publish_anomaly_gate()` and `evaluate_publish_anomaly_gate_from_paths()`.
- Keep `serialize_gate_report_bytes()` canonical (`indent=2, sort_keys=True, ensure_ascii=False` + trailing `\n`) and update `render_gate_report_text()` to display overridden anomaly reasons when present.

---

### `src/ets2_realism/publish/steamcmd.py` (service, file-I/O / subprocess)

**Analog:** `src/ets2_realism/publish/steamcmd.py` (in-place extension for `D-05` `cached_login` + `working_dir`)

**Auth mode type & failure patterns** (lines 30, 48–53):
```python
SteamAuthMode = Literal["totp", "config_vdf"]  # Extend to Literal["totp", "config_vdf", "cached_login"]

_AUTH_FAILURE_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (re.compile(r"Invalid Login Auth Code", re.IGNORECASE), "invalid_auth_code"),
    (re.compile(r"Access Denied", re.IGNORECASE), "access_denied"),
    (re.compile(r"Rate Limit Exceeded", re.IGNORECASE), "rate_limit_exceeded"),
    (re.compile(r"Cached credentials not found", re.IGNORECASE), "cached_credentials_missing"),
)
```
Also match SteamCMD password-prompt / expired-cache failure variants (e.g., `Two-factor code mismatch`, `Login Failure`, or `FAILED login with result code 5` / `No cached credentials`) cleanly without breaking existing 4 classifications, and when `auth_mode == "cached_login"` and auth fails, append actionable refresh guidance (`steamcmd.exe +login <user>`) to `error_summary` (never echoing the literal username!).

**Runscript renderer** (lines 217–247):
```python
def render_steamcmd_runscript(
    *,
    auth_mode: SteamAuthMode,
    username: str,
    vdf_path: Path,
    password: str | None = None,
    totp_code: str | None = None,
) -> str:
    clean_user = validate_runscript_token(username, field_name="username")
    clean_vdf = validate_runscript_token(str(vdf_path.resolve()), field_name="vdf_path")

    if auth_mode == "totp":
        ...
        login_line = f'login "{clean_user}" "{clean_pass}" "{clean_totp}"'
    elif auth_mode == "cached_login":
        if password is not None:
            raise ValueError("password must not be provided for auth_mode='cached_login'")
        if totp_code is not None:
            raise ValueError("totp_code must not be provided for auth_mode='cached_login'")
        login_line = f'login "{clean_user}"'
    else:
        ...
```

**Backward-compatible `SubprocessRunner` & conditional `working_dir` (`cwd`)** (lines 118–133, 560–615, 710–730):
- Existing Phase 13 test fakes in `tests/test_publish_steamcmd.py` (e.g. lines 2982–2995, 3032–3045) do **not** declare `cwd` in their signature!
- Pattern: keep `working_dir: Path | None = None` on `run_steamcmd_publish()`. Pass `cwd=str(working_dir)` to `runner(...)` **only when `working_dir is not None`** (so `working_dir=None` invokes `runner(...)` with the exact Phase 13 keyword set, preserving 100% backward compatibility with all existing fakes).
- In `cached_login` mode (lines 529–580):
  - Reject non-`None` `password`, `shared_secret_b64`, and `config_vdf_b64` via `ValueError` (never echoing values).
  - Do **not** override `child_env["HOME"]` or `child_env["XDG_DATA_HOME"]` — preserve SteamCMD's native `config/` cache.
  - Still write ephemeral `0600` `upload.runscript` into `work_dir` and zero-shred + `rmtree` in `finally:`.

---

### `src/ets2_realism/publish/ledger.py` (service / store, CRUD / file-I/O)

**Analog:** `src/ets2_realism/publish/ledger.py` (in-place extension for `D-10` `--phase-a-handoff` when `ENABLE_CLOUD_PHASE_B != 'true'`)

**Core finalization signature & guard pattern** (lines 222–265):
```python
def finalize_published_ledger(
    existing_ledger: PublishedLedger,
    candidate_states: Mapping[Season, PublishedEditionState | None],
    receipts: Sequence[SteamCmdPublishReceipt],
    *,
    changed_editions: Collection[Season] = (),
    snapshot_changed_editions: Collection[Season] = (),
    state_path: Path | None = None,
    write_state: bool = False,
    changelogs_in_dir: Path | None = None,
    changelogs_out_dir: Path | None = None,
    promote_candidates_without_receipts: bool = False,
) -> LedgerFinalizationResult:
    if write_state and state_path is None:
        raise ValueError("state_path is required when write_state=True")
    if (changelogs_in_dir is None) != (changelogs_out_dir is None):
        raise ValueError(
            "changelogs_in_dir and changelogs_out_dir must both be provided or both be None"
        )
    if promote_candidates_without_receipts and receipts:
        raise ValueError(
            "promote_candidates_without_receipts=True cannot be combined with SteamCMD receipts"
        )
```
**Per-edition selective advancement & symlink-safe changelog promotion** (lines 285–366):
- When `promote_candidates_without_receipts=False` (default — Cloud Phase B & `local-sync`): unchanged; advances edition ONLY when `receipt is not None and receipt.ok`.
- When `promote_candidates_without_receipts=True` (opt-in-off Phase A handoff): for each edition in `changed_set`, advance to `candidate` and include in `advanced_editions` so lines 340–355 automatically copy `CHANGELOG_{EDITION}.md` from `changelogs_in_dir` to `changelogs_out_dir` with symlink/junction/escape checks and atomic `_write_bytes_atomic()`.

---

### `src/ets2_realism/publish/workflow_summary.py` (utility / formatter, transform)

**Analogs:**
- `src/ets2_realism/publish/workflow_summary.py` (existing `pr-body`, `receipt-summary`, `_sanitize_markdown_inline`, `_render_alert_bullets`)
- `src/ets2_realism/audit/workflow_summary.py` (lines 76–101, issue body normalization/truncation pattern)

**Imports & sanitization pattern** (`src/ets2_realism/publish/workflow_summary.py` lines 10–25):
```python
from ets2_realism.normalize.currencies import EXTENDED_GLOBAL_CURRENCIES
from ets2_realism.publish.changelog import (
    _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD,  # pyright: ignore[reportPrivateUsage]
    _sanitize_markdown_inline,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.publish.release import PhaseAReleaseSummary
from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
```
*(Import `AnomalyGateReport` from `ets2_realism.publish.gate` or keep circular-free — NOTE: `publish/gate.py` line 21 imports `load_fetch_summary_json` from `publish/workflow_summary.py`! Avoid a circular import by either accepting `Mapping[str, object]` / loading JSON locally, or moving `load_fetch_summary_json` / using `TYPE_CHECKING`, OR defining `render_publish_alert_issue_markdown` to accept typed/validated objects without creating an import cycle at module import time!)*

**CRITICAL CIRCULAR-IMPORT WARNING:**
- `src/ets2_realism/publish/gate.py:21` does `from ets2_realism.publish.workflow_summary import load_fetch_summary_json` at top level!
- Therefore `src/ets2_realism/publish/workflow_summary.py` MUST NOT do a top-level import from `ets2_realism.publish.gate`. Either pass `AnomalyGateReport` under `if TYPE_CHECKING:` (or import `load_fetch_summary_json` from a shared helper / parse with `AnomalyGateReport` via deferred import or move `load_fetch_summary_json` carefully). Verify with `python -c "import ets2_realism.publish"` and `basedpyright`.

**Preserve existing 6-key `render_release_github_outputs()` contract verbatim** (lines 192–205) and keep `render_release_pr_body_markdown(fetch_data)` backward-compatible by making all new parameters optional keyword-only args (`*, gate_report=None, finalization_result=None, receipts=(), cloud_phase_b_enabled=False, run_url=None`).

**New `render_publish_alert_issue_markdown(...)` pattern** (mirroring `render_publish_receipt_step_summary_markdown` lines 208–292 + `audit/workflow_summary.py` lines 76–101):
- Every dynamic field (`finding.code`, `finding.scope`, `finding.detail`, `receipt.auth_failure_reason`, `receipt.error_summary`, `run_url`, job outcomes) MUST pass through `_sanitize_markdown_inline(..., max_len=...)`.
- Include ONLY sanitized summary bullets (gate blocking reasons, overridden anomalies if any, per-edition receipt status/exit codes/auth failure reason, ledger advancement vs retained/failed editions, and sanitized workflow run URL).
- Enforce a hard character cap (e.g., `<= 58_000` chars) with LF-only trailing newline and zero raw SteamCMD logs or secrets.

---

### `src/ets2_realism/publish/local_sync.py` (NEW: service / orchestrator, file-I/O / batch)

**Analogs:**
- `src/ets2_realism/publish/release.py` (lines 55–95, 130–250: frozen Pydantic v2 summary models, multi-stage orchestration, zero `print()`/`logging`)
- `src/ets2_realism/publish/steamcmd.py` (lines 118–133, 560–750: injectable `SubprocessRunner` protocol, `_write_bytes_atomic`, `run_steamcmd_publish`)

**Imports & AST DAG compliance pattern** (copy isolation boundary from `release.py` + `tests/test_cli_scaffold.py:710-775`):
```python
from __future__ import annotations

import json
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.publish.gate import (
    DEFAULT_MAX_CORE_FALLBACKS,
    AnomalyGateReport,
    evaluate_publish_anomaly_gate_from_paths,
    load_release_summary_json,
)
from ets2_realism.publish.ledger import (
    LedgerFinalizationResult,
    PublishedEditionState,
    PublishedLedger,
    finalize_published_ledger,
    load_published_ledger,
)
from ets2_realism.publish.steamcmd import (
    SteamCmdCredentials,
    SteamCmdPublishReceipt,
    SubprocessRunner,
    run_steamcmd_publish,
    write_publish_receipt,
)
from ets2_realism.publish.vdf import StagingLayout, prepare_steamcmd_upload
from ets2_realism.registry.models import Season
from ets2_realism.validate.workshop import validate_workshop_package
```
- **MUST NOT import:** `ets2_realism.fetch`, `ets2_realism.merge`, `ets2_realism.audit`, `ets2_realism.cli`, `httpx`, `openpyxl`, or `logging`.
- **MUST NOT call:** `print()` anywhere in the module.

**Core orchestration pattern:**
1. **Strict frozen models (`ConfigDict(strict=True, frozen=True, extra="forbid")`):** `LocalSyncEditionOutcome` and `LocalSyncSummary` (recording `bundle_dir`, `downloaded_run_id`, `gate_report`, `dry_run`, `editions`, `finalization`, `git_committed`, `git_pushed`, `ok`, `exit_code`).
2. **Bundle acquisition:** If `bundle_dir is None`, invoke `gh run list --workflow phase-a-release.yml --status success --limit 1 --json databaseId,headSha,url` + `gh run download <id> -n phase-a-release-bundle --dir <tmp>` via injectable `runner`. Resolve both `bundle_dir/dist/...` and `bundle_dir/...` layouts (Pitfall 2 in RESEARCH.md).
3. **Fresh local validation & gate:** Run `validate_workshop_package()` for target edition(s) and `evaluate_publish_anomaly_gate_from_paths(..., allow_core_anomalies=allow_core_anomalies)`. If `not gate_report.allow`, return `exit_code=2` with zero uploads and zero ledger/git writes.
4. **Idempotent SHA comparison (Pitfall 6):** Compare bundle `release_summary.editions[edition].payload_sha256` against local `state/published.json` edition's `payload_sha256`; skip already-synced editions unless `force=True`.
5. **Sequential per-edition `cached_login` upload with independent continuation:** Run `summer` then `winter` (filtered by `target_edition: Literal["all", "summer", "winter"]`): `prepare_steamcmd_upload(...)` -> (unless `dry_run=True`) `run_steamcmd_publish(..., auth_mode="cached_login", credentials=SteamCmdCredentials(username=steam_username), working_dir=steamcmd_executable.parent, runner=runner)`. A Summer failure MUST NOT abort Winter.
6. **Selective local ledger update (`D-07`):** Run `finalize_published_ledger(..., write_state=not dry_run, changelogs_in_dir=..., changelogs_out_dir=...)` advancing ONLY `receipt.ok == True` editions, plus copy `prices.lock.json` if present and non-dry-run.
7. **Strictly opt-in git commit/push (`D-07`):** Only when `git_commit=True` (and `not dry_run`), stage strictly allowlisted release files (`state/published.json`, `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, `CHANGELOG_WINTER.md`), check `git diff --cached --quiet`, commit, and only when `git_push=True` run plain `git push` (never `--force`).

---

### `src/ets2_realism/publish/__init__.py` (config / barrel, static export)

**Analog:** `src/ets2_realism/publish/__init__.py` (lines 1–185)

**RUF022 `__all__` sort invariant** (verified in `tests/test_workflow_summary.py:169-174`):
```python
__all__ = [
    # 1. ALL_CAPS constants (alphabetical)
    # 2. PascalCase classes & TypeAliases (alphabetical)
    # 3. snake_case functions (alphabetical)
]
```
Every newly exported symbol from `local_sync.py`, `workflow_summary.py`, `gate.py`, `steamcmd.py`, or `ledger.py` MUST be placed in this exact 3-group sort order (`(0 if name.isupper() else (1 if name[:1].isupper() else 2), name)`).

---

### `src/ets2_realism/cli/publish_cmd.py` (controller / CLI, request-response)

**Analogs:** `src/ets2_realism/cli/publish_cmd.py` (lines 150–808) + `src/ets2_realism/cli/_common.py` (lines 68–140)

**Handler & error-handling pattern** (lines 150–230, 326–395):
```python
def _handle_publish_local_sync(args: argparse.Namespace) -> int:
    # 1. Extract typed args via cast(...)
    # 2. Validate mutually-dependent flags upfront (--git-push requires --git-commit, etc.)
    # 3. Delegate to domain orchestrator in try / except (OSError, ValueError, ValidationError) as exc:
    #      print(f"error: publish local-sync failed: {exc}", file=sys.stderr)
    #      return 1
    # 4. Emit JSON or concise text summary via _emit_text_output(..., out_path=out_path, append=False)
    # 5. Return deterministic POSIX exit code (0 allow/ok, 2 gate blocked, 1 error/upload failure)
```

**Existing handlers to extend cleanly:**
- `_handle_publish_gate` (lines 194–223) + parser (lines 590–635): add `--allow-core-anomalies` (`action="store_true"`).
- `_read_steamcmd_credentials_from_env` (lines 226–251): add `auth_mode == "cached_login"` branch reading ONLY `STEAM_USERNAME` (zero password/TOTP/config_vdf env vars).
- `_handle_publish_steamcmd_run` (lines 304–387) + parser (lines 697–760):
  - Extend `--auth-mode` choices to `("totp", "config_vdf", "cached_login")`.
  - Add optional `--release-summary` (`type=Path, default=None`) to resolve `payload_sha256` and `package_version` from `dist/release_summary.json` without YAML JSON parsing.
  - When `auth_mode == "cached_login"`, pass `working_dir=steamcmd_executable.parent`.
- `_handle_publish_finalize_ledger` (lines 390–442) + parser (lines 762–806): add `--phase-a-handoff` (`action="store_true"`) mapping to `promote_candidates_without_receipts=phase_a_handoff`.
- `_handle_publish_format_summary` (lines 150–191) + parser (lines 549–588):
  - Extend `--mode` choices to `("step-summary", "pr-body", "github-output", "receipt-summary", "alert-issue")`.
  - Allow repeatable `--receipt` (`action="append"`) or preserve single-path default compatibility for `receipt-summary`, plus optional `--gate-report`, `--finalization-report`, `--cloud-phase-b`, `--summer-job-result`, `--winter-job-result`, `--run-url`, `--max-chars`.
- **New `local-sync` subcommand** registered inside `register_publish_parser()` (`publish_subparsers.add_parser("local-sync", ...)`): expose `--bundle-dir`, `--steamcmd`, `--steam-username`, `--summer-item-id`, `--winter-item-id`, `--target-edition`, `--layout`, `--state`, `--prices-lock`, `--changelogs-out-dir`, `--receipts-dir`, `--allow-core-anomalies`, `--force`, `--dry-run`, `--git-commit`, `--git-push`, `--out`, `--json`.

*(Remember: `tests/test_docs_sync.py:293-336` automatically validates every subcommand and `--long-flag` registered in `build_parser()` against `docs/CLI_REFERENCE.md`!)*

---

### `.github/workflows/phase-a-release.yml` (config / CI workflow, event-driven / batch)

**Analogs:**
- `.github/workflows/phase-a-release.yml` (lines 1–195: schedule, fetch, release, validate, `snapshots-latest`, persistent `release/phase-a-weekly` PR)
- `.github/workflows/workshop-spike.yml` (lines 43–215: pinned SHAs, `persist-credentials: false`, `lib32gcc-s1` + `steamcmd_linux.tar.gz`, step-scoped `STEAM_*`, `steamcmd-prep` + `steamcmd-run`, `if: always()` receipt summary & upload)
- `.github/workflows/osm-speed-audit.yml` (lines 92–132: `gh label create --force`, `gh issue list`/`edit`/`create` with `--body-file`, and `gh issue close --comment`)

**Pinned 40-char Action SHAs to copy verbatim** (`workshop-spike.yml` lines 51, 56, 76, 108):
```yaml
actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5
actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4
actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4
```

**Top-level triggers & least-privilege permissions pattern** (`D-01`, `D-14`, `PUB-07`):
```yaml
on:
  schedule:
    - cron: "0 6 * * 5"
  workflow_dispatch:
    inputs:
      dry_run:
        description: "Preview build/gate/VDF without uploading to Steam or mutating releases/PRs/issues"
        required: false
        type: boolean
        default: true
      target_edition:
        description: "Target seasonal edition for Phase B upload"
        required: false
        type: choice
        options:
          - all
          - summer
          - winter
        default: all
      force_publish_override:
        description: "Bypass hash no-op and Core fetch/price anomaly gate ONLY (never bypasses SCS Validator or taint)"
        required: false
        type: boolean
        default: false

permissions:
  contents: read

concurrency:
  group: phase-a-release
  cancel-in-progress: false
```

**Job-level isolation pattern across the 4 jobs:**
1. **`build-and-validate`** (inherits `contents: read`; `persist-credentials: false`; zero `environment:`; zero `STEAM_*`):
   - Normalizes trigger inputs via `env:` (branching on `github.event_name == 'schedule'` so scheduled Friday runs set `effective_dry_run=false`, `target_edition=all`, `force_publish_override=false`).
   - Copies `state/prices.lock.json` -> `dist/prices.lock.json` before `ets2-realism fetch --lock-path dist/prices.lock.json --json > dist/fetch_summary.json`.
   - Runs `ets2-realism publish release` **without** `--write-state`, using `--prices-lock dist/prices.lock.json --out-dir dist --changelogs-dir dist/changelogs`.
   - Emits `dist/validation-summer.json` and `dist/validation-winter.json` (`validate workshop ... --json`), runs `validate local`, `audit taint`, and `registry snapshot-verify`.
   - Captures `publish gate` exit code cleanly (`0 -> gate_allowed=true`, `2 -> gate_allowed=false` with `::warning::`, `1 -> exit 1`).
   - Uploads `phase-a-release-bundle` containing strictly `dist/` subpaths (`dist/workshop`, `dist/local`, `dist/snapshots`, `dist/changelogs`, `dist/prices.lock.json`, `dist/fetch_summary.json`, `dist/release_summary.json`, `dist/validation-summer.json`, `dist/validation-winter.json`, `dist/gate_report.json`).
2. **`publish-workshop-summer`** (`needs: [build-and-validate]`; `environment: workshop-summer`; `persist-credentials: false`; step-scoped `STEAM_*`):
   - `if:` requires `vars.ENABLE_CLOUD_PHASE_B == 'true'` AND `needs.build-and-validate.outputs.gate_allowed == 'true'` AND `(target_edition == 'all' || target_edition == 'summer')` AND `(summer_changed == 'true' || force_publish_override == 'true')`.
   - Copies `workshop-spike.yml` lines 107–215 (`download-artifact`, `validate workshop`, `audit taint`, `steamcmd-prep` [dry-run safe if `STEAM_ITEM_ID` empty], conditional `if: effective_dry_run != 'true'` native `steamcmd_linux.tar.gz` install + `steamcmd-run --release-summary dist/release_summary.json --receipt-out dist/receipts/summer-receipt.json`, `if: always()` `receipt-summary` + `upload-artifact` named `workshop-receipt-summer` containing ONLY `dist/receipts/summer-receipt.json`).
3. **`publish-workshop-winter`** (`needs: [build-and-validate, publish-workshop-summer]`; `environment: workshop-winter`; `persist-credentials: false`; step-scoped `STEAM_*`):
   - `if: !cancelled() && needs.build-and-validate.result == 'success' && vars.ENABLE_CLOUD_PHASE_B == 'true' && ...` (runs sequentially after Summer and still runs if Summer fails, per `D-03`).
   - Uploads ONLY `dist/receipts/winter-receipt.json` under `workshop-receipt-winter`.
4. **`finalize-release`** (`needs: [build-and-validate, publish-workshop-summer, publish-workshop-winter]`; `permissions: { contents: write, pull-requests: write, issues: write }`; checkout **without** `persist-credentials: false`; zero `environment:`; zero `STEAM_*`):
   - `if: !cancelled() && needs.build-and-validate.result == 'success' && needs.build-and-validate.outputs.effective_dry_run != 'true'`.
   - Downloads `phase-a-release-bundle` (`path: dist`) and pattern-matched receipts (`pattern: workshop-receipt-*`, `merge-multiple: true`, `path: dist/receipts`).
   - Runs rolling `snapshots-latest` GitHub Release step (copied from `phase-a-release.yml:133-164`, preserving `gh api` 200/404 status detection).
   - Copies `dist/prices.lock.json` -> `state/prices.lock.json` and runs `publish finalize-ledger --write-state` (with `--receipt` args in Cloud Phase B mode, or `--phase-a-handoff` when `cloud_phase_b_enabled != 'true'` and `gate_allowed == 'true'`).
   - Upserts persistent `release/phase-a-weekly` PR via `git push --force origin HEAD:release/phase-a-weekly` + `gh pr list`/`edit`/`create --body-file dist/pr_body.md` (rendered by `publish format-summary --mode pr-body`).
   - Mirrors `osm-speed-audit.yml:92-132` verbatim for `workshop-publish-alert`:
```yaml
gh label create workshop-publish-alert \
  --description "Automated Phase A/B Steam Workshop publish gate or upload failure alert" \
  --color "d93f0b" \
  --force || true

EXISTING_ISSUE=$(gh issue list \
  --label workshop-publish-alert \
  --state open \
  --json number \
  --jq '.[0].number // empty')

if [ -n "$EXISTING_ISSUE" ]; then
  gh issue edit "$EXISTING_ISSUE" --title "$ISSUE_TITLE" --body-file "$ISSUE_BODY_FILE"
else
  gh issue create --label workshop-publish-alert --title "$ISSUE_TITLE" --body-file "$ISSUE_BODY_FILE"
fi
```
   - Auto-closes open `workshop-publish-alert` issue on clean unfiltered run (`target_edition == 'all'` AND `gate_allowed == 'true'` AND neither publish job failed).

---

### `.gitignore` (config, static)

**Analog:** `.gitignore` (lines 1–24)

Append a clear section ignoring local maintainer SteamCMD config files without ignoring the checked-in launchers:
```gitignore
# Local maintainer Workshop sync config (never commit local item IDs or usernames)
scripts/local_workshop_sync.local.json
```

---

### `tests/test_publish_gate.py` (test, unit / CLI)

**Analog:** `tests/test_publish_gate.py` (lines 1–120 fixture builders; lines 2610–2651 CLI help + AST no-`print`/`logging` contract)

- Reuse `_sample_fetch_summary_payload()`, `_sample_validation_report_payload()`, and `_sample_release_summary_payload()` (lines 24–119).
- Add parametrized tests verifying `allow_core_anomalies=True` (and CLI `--allow-core-anomalies`):
  - Bypasses Core `±25%` price jump, Core `>6` runtime fallbacks, Core Tier 1 outage, and `fetch_ok=False` -> `allow=True, exit_code=0`, findings moved to `overridden_anomaly_reasons`.
  - **NEVER** bypasses any SCS Validator error (`00001`–`00010`), warning (`WARN 00001`/`00002`), `ETS2R-INV-LICENSE-TAINT`, missing validation reports, or `release_summary` `validation_ok=False` -> `allow=False, exit_code=2`.
- Update `test_cli_publish_help_lists_all_six_subcommands_and_domain_modules_have_no_print_or_logging` (lines 2613–2651) to include `"local-sync"` and also scan `src/ets2_realism/publish/local_sync.py` (plus `gate.py`, `steamcmd.py`, `ledger.py`).

---

### `tests/test_publish_steamcmd.py` (test, unit / CLI)

**Analog:** `tests/test_publish_steamcmd.py` (lines 1–130, 2970–3072)

- Reuse `clone_workshop()`, `BASELINE_DIR`, and injectable `SubprocessRunner` fakes.
- Add tests for:
  - `render_steamcmd_runscript(auth_mode="cached_login", ...)` emits `@ShutdownOnFailedCommand 1`, `@NoPromptForPassword 1`, `login "<user>"`, rejects non-`None` `password` or `totp_code`.
  - `run_steamcmd_publish(auth_mode="cached_login", working_dir=...)` passes `cwd=str(working_dir)`, does **not** mutate `HOME` or `XDG_DATA_HOME`, rejects password/TOTP/`config_vdf`, shreds `upload.runscript`, and returns actionable `steamcmd.exe +login` refresh hint on `cached_credentials_missing` / expired cache.
  - CLI `publish steamcmd-run --auth-mode cached_login` and `--release-summary` SHA/version auto-binding.
  - Verify existing fakes without `cwd` parameter continue passing unchanged when `working_dir=None`.

---

### `tests/test_publish_ledger.py` (test, unit / CLI)

**Analog:** `tests/test_publish_ledger.py` (lines 1–100) + `tests/test_publish_gate.py` CLI `finalize-ledger` tests (lines 2590–2610)

- Reuse `_sample_edition_state()` (lines 36–51).
- Add tests for `promote_candidates_without_receipts=True` (`--phase-a-handoff`):
  - Advances changed editions + promotes candidate changelogs when `receipts=()`.
  - Raises `ValueError` (CLI exit `1`) if combined with any non-empty `receipts` sequence.
  - Partial Cloud Phase B failure (Summer `ok=True`, Winter `ok=False`) advances ONLY Summer and promotes ONLY `CHANGELOG_SUMMER.md`, leaving Winter retained for idempotent retry.

---

### `tests/test_workflow_summary.py` (test, unit / CLI)

**Analog:** `tests/test_workflow_summary.py` (lines 1–120; RUF022 `__all__` check lines 169–174; exact 6-key `github-output` check lines 302–332)

- Keep existing `render_release_github_outputs()` 6-key test and `render_release_pr_body_markdown(fetch_data)` tests intact.
- Add tests for:
  - `render_publish_alert_issue_markdown(...)` + CLI `publish format-summary --mode alert-issue`: Markdown/HTML/backtick injection sanitization, zero secret leakage, truncation cap, gate blocking bullets + per-edition receipt summaries + sanitized run URL.
  - Enhanced `render_release_pr_body_markdown(...)` with optional Phase B `gate_report`, `finalization_result`, and `receipts`.

---

### `tests/test_publish_workflow.py` (test, contract / static)

**Analog:** `tests/test_publish_workflow.py` (lines 26–90 extractors; lines 113–149 universal SHA/inline-Python/checkout gate; lines 469–506 `_extract_job_block()`; lines 509–675 2-job secret isolation template; lines 678–771 `WORKSHOP_PUBLISHING.md` contract)

**CRITICAL EXISTING ASSERTIONS TO UPDATE CAREFULLY:**
1. Lines 146–148 (`test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`): currently asserts `"persist-credentials: false" not in release_text` globally on `phase-a-release.yml`. Refactor to use `_extract_job_block()` so `build-and-validate`, `publish-workshop-summer`, and `publish-workshop-winter` **MUST** contain `persist-credentials: false`, while `finalize-release` **MUST NOT** contain `persist-credentials: false`.
2. Lines 161–397 (Phase A single-job tests referencing `release-phase-a:`, `force_run:`, `FORCE_RUN: ${{ inputs.force_run }}`, global zero-Steam-secrets, `text.count("ets2-realism publish format-summary") == 3`, `--write-state` in build job): evolve into job-scoped 4-job assertions using `_extract_job_block()` across:
   - `build-and-validate` (zero `STEAM_*`/`environment:`/`steamcmd`, read-only `persist-credentials: false`, no `--write-state`, runs `publish gate`, uploads `phase-a-release-bundle`)
   - `publish-workshop-summer` (`environment: workshop-summer`, `vars.ENABLE_CLOUD_PHASE_B == 'true'`, `persist-credentials: false`, step-scoped `STEAM_*`, dry-run preview without SteamCMD, receipt-only upload)
   - `publish-workshop-winter` (`needs: [build-and-validate, publish-workshop-summer]`, `!cancelled()`, `environment: workshop-winter`, `persist-credentials: false`, step-scoped `STEAM_*`, receipt-only upload)
   - `finalize-release` (`permissions: contents: write / pull-requests: write / issues: write`, zero `STEAM_*`/`environment:`/`steamcmd`, `pattern: workshop-receipt-*`, `merge-multiple: true`, `snapshots-latest`, `finalize-ledger`, persistent `release/phase-a-weekly` PR, deduplicated `workshop-publish-alert` issue + auto-close)
3. Keep `test_workshop_spike_workflow_*` (lines 509–675) green (`D-16`) and extend `test_workshop_publishing_runbook_*` (lines 678–771) with new Phase 14 tokens (`local-sync`, `cached_login`, `local_workshop_sync.ps1`, `ENABLE_CLOUD_PHASE_B`, Task Scheduler `Start in` / never `SYSTEM`).

---

### `tests/test_publish_local_sync.py` (NEW: test, unit / CLI / contract)

**Analogs:**
- `tests/test_publish_steamcmd.py` (injectable `SubprocessRunner` fakes, `clone_workshop`, `BASELINE_DIR`)
- `tests/test_publish_gate.py` (lines 2613–2651: CLI `main([...])` + `capsys` + AST no-`print`/`logging` checks)
- `tests/test_publish_workflow.py` (lines 560–566, 680–708: UTF-8 no-BOM LF check, `check_license_taint_bytes`, zero workstation paths)

Cover:
1. `--bundle-dir` path resolution for both Phase 14 (`dist/...`, `changelogs/CHANGELOG_*.md`) and legacy Phase A bundle layouts.
2. Default `gh run list` + `gh run download` path using mock `SubprocessRunner` (never invoking `fetch`).
3. Gate block -> exit `2`, zero SteamCMD calls, zero ledger or git mutations.
4. Idempotent SHA-256 skip when local `state/published.json` already matches bundle (overridden only by `--force`).
5. Partial upload failure (Summer `ok=True`, Winter `ok=False`) -> sequential continuation, Summer ledger+changelog promoted, Winter retained.
6. `--dry-run` -> `steamcmd-prep` runs, zero SteamCMD execution, zero ledger/git writes.
7. Opt-in `--git-commit` / `--git-push` (plain `git push`, never `--force`, stages only allowlisted release files, `--git-push` without `--git-commit` rejected).
8. Clean-room & hygiene contract tests on `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd`, and `.gitignore` (`UTF-8` no-BOM, zero taint via `check_license_taint_bytes`, zero workstation paths like `D:\` or `ETS2Data`, zero dot-sourcing of user config).

---

### `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md` (docs, static)

**Analogs:** Each file itself + enforced by `tests/test_docs_sync.py` and `tests/test_publish_workflow.py:678-771`.

- **`docs/WORKSHOP_PUBLISHING.md`:** Keep `"Easy Local Friday Upload"` BEFORE `"Optional Cloud Hidden-Item Spike"` (asserted by `tests/test_publish_workflow.py:745`!) and preserve the `mod_items_data.sii` backup warning window (lines 748–753). Add:
  - 1-command local SteamCMD updater (`ets2-realism publish local-sync`, `cached_login`, `scripts/local_workshop_sync.{ps1,cmd}`, `scripts/local_workshop_sync.local.json` template).
  - Copy-paste **Windows Task Scheduler** registration snippet explicitly specifying: run under the maintainer's own user account (never `NT AUTHORITY\SYSTEM`), set **Start in** to the SteamCMD directory (so relative `config\` cache resolves), and pass `-NoPause`.
  - Opt-in Cloud Phase B cutover instructions (`vars.ENABLE_CLOUD_PHASE_B = 'true'`, `workshop-summer` / `workshop-winter` `STEAM_ITEM_ID` secrets, `vars.STEAM_AUTH_MODE`, `vars.WORKSHOP_LAYOUT`, `workflow_dispatch` inputs `dry_run` / `target_edition` / `force_publish_override`, `workshop-publish-alert` issue).
- **`docs/CLI_REFERENCE.md`:** Copy exact `### publish finalize-ledger` table format (lines 727–763). Document `### publish local-sync` in TOC + body, and add every new `--long-flag` (`--allow-core-anomalies`, `--release-summary`, `--phase-a-handoff`, new `--mode alert-issue` options, `cached_login` in Environment Variables). Verified automatically by `tests/test_docs_sync.py:293-336`.
- **`docs/ARCHITECTURE.md`:** Update lines 188–200 (`Quarantined Workflow Summaries & Hardened CI/CD`) and Key Abstractions table to describe the 4-job opt-in Phase A→B pipeline, `publish/local_sync.py`, and `workshop-publish-alert`. Avoid stale tokens (`0.1.0`, `cli.py`, `ETS2Data`, `D:\`).

---

## Shared Patterns

### 1. Strict Frozen Pydantic v2 Models & Canonical JSON Serialization
**Source:** `src/ets2_realism/publish/gate.py` (lines 48–75, 487–491) & `src/ets2_realism/publish/ledger.py` (lines 176–180, 193–212)
**Apply to:** `gate.py`, `steamcmd.py`, `ledger.py`, `local_sync.py`
```python
class ExampleModel(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

def serialize_model_bytes(model: BaseModel) -> bytes:
    payload: object = model.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```
All file writes use atomic temp-file + `os.replace()` (`_write_bytes_atomic`) with UTF-8 no-BOM LF endings; all JSON reads reject UTF-8 BOM (`b"\xef\xbb\xbf"`).

### 2. AST DAG Isolation & Domain Purity (Zero `print()` / Zero `logging`)
**Source:** `tests/test_cli_scaffold.py` (lines 710–775) & `tests/test_publish_gate.py` (lines 2633–2651)
**Apply to:** All modules under `src/ets2_realism/publish/` (especially new `local_sync.py`)
- `publish/` MUST NEVER import `ets2_realism.fetch`, `ets2_realism.merge`, `ets2_realism.audit`, `ets2_realism.cli`, `httpx`, `openpyxl`, or `logging`.
- Domain modules return typed Pydantic models or raise `ValueError` / `FileNotFoundError` / `OSError`; only `src/ets2_realism/cli/publish_cmd.py` prints to stdout/stderr or returns POSIX exit codes.

### 3. CLI Error Handling, Output Emission & Parser Registration
**Source:** `src/ets2_realism/cli/_common.py` (lines 68–80) & `src/ets2_realism/cli/publish_cmd.py` (lines 150–223)
**Apply to:** All subcommands in `src/ets2_realism/cli/publish_cmd.py`
```python
try:
    result = domain_call(...)
    _emit_text_output(rendered, out_path=out_path, append=False)
except (OSError, ValueError, ValidationError) as exc:
    print(f"error: publish <subcmd> failed: {exc}", file=sys.stderr)
    return 1
```
All `--out` writes use `_emit_text_output()` (atomic overwrite or inode-preserving UTF-8 LF append). Every registered subcommand and `--long-flag` MUST be mirrored verbatim in `docs/CLI_REFERENCE.md`.

### 4. Sanitized Markdown Rendering
**Source:** `src/ets2_realism/publish/workflow_summary.py` (lines 11–14, 111–131, 208–292)
**Apply to:** `workflow_summary.py` (`pr-body`, `alert-issue`, `receipt-summary`, `step-summary`)
- Sanitize every untrusted/dynamic inline string via `_sanitize_markdown_inline(value, max_len=...)`.
- Never embed raw SteamCMD stdout/stderr, secrets, or unescaped user input in PR bodies or alert issues.

### 5. Universal GitHub Actions Security Contract
**Source:** `tests/test_publish_workflow.py` (lines 113–149, 469–675)
**Apply to:** `.github/workflows/phase-a-release.yml`
- UTF-8 no-BOM, LF-only, trailing LF newline.
- Every `uses:` pinned to 40-char lowercase hex commit SHA (`@<40-hex> # vX`).
- Zero `${{ }}` inside any `run:` shell block (pass everything via `env:` and validate choices with `case`).
- Zero inline Python (`python -c`, `python -`, heredocs `<<'PY'`).
- Zero `pull_request` / `pull_request_target` triggers; zero third-party SteamCMD/PR/issue Actions; zero Docker containers.
- `persist-credentials: false` on every read-only job (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`).
- Zero `STEAM_*` secrets or `environment:` in `build-and-validate` and `finalize-release`.

### 6. Clean-Room Zero-Taint Hygiene
**Source:** `tests/test_publish_workflow.py` (lines 560–566, 680–708)
**Apply to:** All new scripts (`scripts/local_workshop_sync.{ps1,cmd}`), workflows, and docs
- UTF-8 no-BOM; zero `FORBIDDEN_LICENSE_TAINT_PATTERNS` (verified via `check_license_taint_bytes`); zero hardcoded workstation paths (`D:\`, `ETS2Data`).

---

## No Analog Found

Files with no close codebase analog (planner should use RESEARCH.md patterns + Shared Pattern #6):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `scripts/local_workshop_sync.ps1` | script / launcher | batch / CLI wrapper | First PowerShell script in repo (`scripts/` only has Python `generate_icons.py`); follow RESEARCH.md (`ConvertFrom-Json` on gitignored `scripts/local_workshop_sync.local.json`, CLI > env > JSON precedence, `-NoPause` for Task Scheduler, zero dot-sourcing, UTF-8 no-BOM, zero passwords/secrets, zero workstation paths) |
| `scripts/local_workshop_sync.cmd` | script / wrapper | batch / CLI wrapper | First `.cmd` wrapper in repo; follow RESEARCH.md 9-line UTF-8 no-BOM wrapper (`where pwsh.exe` -> `pwsh.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*` with `powershell.exe` 5.1 fallback, propagating `%ERRORLEVEL%`) |

---

## Metadata

**Analog search scope:** `.github/workflows/`, `src/ets2_realism/publish/`, `src/ets2_realism/cli/`, `src/ets2_realism/audit/`, `scripts/`, `tests/`, `docs/`, `.gitignore`
**Files scanned:** 18 tracked analog files read in full or targeted non-overlapping slices
**Pattern extraction date:** 2026-12-21
