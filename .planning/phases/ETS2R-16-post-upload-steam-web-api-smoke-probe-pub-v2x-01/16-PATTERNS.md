# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) - Pattern Map

**Mapped:** 2026-12-27
**Files analyzed:** 14
**Analogs found:** 14 / 14

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/ets2_realism/publish/smoke_probe.py` [NEW] | utility / leaf service | request-response | `src/ets2_realism/publish/totp.py` (+ `src/ets2_realism/vfs/types.py`) | role-match (leaf + DI + bounded stream) |
| `src/ets2_realism/publish/steamcmd.py` [MOD] | service | batch / process-orchestration + request-response | `src/ets2_realism/publish/steamcmd.py` (in-place) | exact |
| `src/ets2_realism/publish/local_sync.py` [MOD] | service | batch / orchestration | `src/ets2_realism/publish/local_sync.py` (in-place) | exact |
| `src/ets2_realism/publish/workflow_summary.py` [MOD] | utility / formatter | transform | `src/ets2_realism/publish/workflow_summary.py` (+ `src/ets2_realism/publish/changelog.py`) | exact |
| `src/ets2_realism/publish/__init__.py` [MOD] | barrel / exports | static config | `src/ets2_realism/publish/__init__.py` (in-place) | exact |
| `src/ets2_realism/cli/publish_cmd.py` [MOD] | controller / CLI handler | request-response | `src/ets2_realism/cli/publish_cmd.py` (+ `src/ets2_realism/cli/_common.py`) | exact |
| `.github/workflows/phase-a-release.yml` [MOD] | config / CI workflow | event-driven / batch | `.github/workflows/phase-a-release.yml` (in-place) | exact |
| `.github/workflows/workshop-spike.yml` [MOD] | config / CI workflow | event-driven / batch | `.github/workflows/workshop-spike.yml` (in-place) | exact |
| `docs/CLI_REFERENCE.md` [MOD] | documentation | reference | `docs/CLI_REFERENCE.md` (in-place; guarded by `tests/test_docs_sync.py`) | exact |
| `tests/test_publish_smoke_probe.py` [NEW] | test | unit / request-response / CLI / AST | `tests/test_publish_steamcmd.py` + `tests/test_publish_local_sync.py` | role-match |
| `tests/test_publish_steamcmd.py` [MOD] | test | unit / process-orchestration | `tests/test_publish_steamcmd.py` (in-place) | exact |
| `tests/test_publish_local_sync.py` [MOD] | test | unit / batch orchestration / CLI | `tests/test_publish_local_sync.py` (in-place) | exact |
| `tests/test_workflow_summary.py` [MOD] | test | unit / transform | `tests/test_workflow_summary.py` (in-place) | exact |
| `tests/test_publish_workflow.py` [MOD] | test | config / CI contract gates | `tests/test_publish_workflow.py` (in-place) | exact |

---

## Pattern Assignments

### `src/ets2_realism/publish/smoke_probe.py` [NEW] (utility / leaf service, request-response)

**Primary Analog:** `src/ets2_realism/publish/totp.py` (zero-internal-import stdlib + `pydantic` leaf inside `publish/`)
**Secondary Analogs:** `src/ets2_realism/vfs/types.py` (bounded chunked binary stream reader), `src/ets2_realism/publish/local_sync.py` (canonical sorted JSON byte serializer)

**Zero-internal-import leaf & RUF022 `__all__` pattern** (`src/ets2_realism/publish/totp.py`, lines 1-34):
```python
"""Zero-dependency Python 3.12 stdlib Steam Guard 5-char HMAC-SHA1 TOTP generator."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import math
import struct
import time
from collections.abc import Callable
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

STEAM_TOTP_ALPHABET: Final[str] = "23456789BCDFGHJKMNPQRTVWXY"
STEAM_TOTP_DIGITS: Final[int] = 5
STEAM_TOTP_PERIOD_SECONDS: Final[int] = 30
DEFAULT_MIN_REMAINING_SECONDS: Final[float] = 5.0
BOUNDARY_SAFETY_MARGIN_SECONDS: Final[float] = 0.25

__all__ = [
    "BOUNDARY_SAFETY_MARGIN_SECONDS",
    "DEFAULT_MIN_REMAINING_SECONDS",
    "STEAM_TOTP_ALPHABET",
    "STEAM_TOTP_DIGITS",
    "STEAM_TOTP_PERIOD_SECONDS",
    "SteamTotpResult",
    "decode_shared_secret",
    "generate_steam_totp_code",
    "mint_steam_totp",
]
```
*Apply to `smoke_probe.py`:* Import ONLY stdlib modules (`json`, `math`, `ssl`, `time`, `urllib.error`, `urllib.parse`, `urllib.request`, `collections.abc`, `typing`) and `pydantic` (`BaseModel`, `ConfigDict`, `Field`, `model_validator`). Zero `ets2_realism.*`, `httpx`, `openpyxl`, `logging`, or `print()`.

**Frozen strict DTO + `bool`-safe finite numeric validation** (`src/ets2_realism/publish/totp.py`, lines 37-81):
```python
class SteamTotpResult(BaseModel):
    """Result of minting a 5-character Steam Guard TOTP authentication code."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    code: str = Field(min_length=STEAM_TOTP_DIGITS, max_length=STEAM_TOTP_DIGITS)
    timestamp: int = Field(ge=0)
    seconds_remaining: float = Field(gt=0.0, le=float(STEAM_TOTP_PERIOD_SECONDS))
    waited_for_boundary: bool
```
```python
def _validate_min_remaining_seconds(value: float) -> float:
    period = float(STEAM_TOTP_PERIOD_SECONDS)
    if isinstance(value, bool) or not math.isfinite(value) or not (0.0 <= value < period):
        raise ValueError(
            f"min_remaining_seconds must be finite and in [0.0, {period}), got {value!r}"
        )
    return float(value)
```
*Apply to `smoke_probe.py`:* Use `ConfigDict(strict=True, frozen=True, extra="forbid")` on `SmokeProbeResult` with `@model_validator(mode="after")` enforcing `self.verified == (self.status == "verified")`, and reject `isinstance(x, bool)` + non-finite floats on `publishedfileid`, `timeout_seconds`, `max_attempts`, `pre_time_updated`, and `upload_started_epoch`.

**Injectable `clock` / `sleeper` DI seam** (`src/ets2_realism/publish/totp.py`, lines 105-115):
```python
def mint_steam_totp(
    shared_secret_b64: str,
    *,
    min_remaining_seconds: float = DEFAULT_MIN_REMAINING_SECONDS,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> SteamTotpResult:
```
*Apply to `smoke_probe.py`:* Expose keyword-only `transport: SteamWebApiPostTransport | None = None`, `clock: Callable[[], float] = time.time`, and `sleeper: Callable[[float], None] = time.sleep` on `query_published_file_details()` and `run_post_upload_smoke_probe()`.

**Bounded 64 KiB chunked stream reader (inline local copy to stay zero-internal-import)** (`src/ets2_realism/vfs/types.py`, lines 40-70):
```python
class _ReadableBinaryStream(Protocol):
    """Minimal structural protocol accepted by ``read_stream_bounded()``."""

    def read(self, size: int = ..., /) -> bytes: ...


def read_stream_bounded(
    stream: _ReadableBinaryStream,
    max_bytes: int,
    *,
    chunk_size: int = DEFAULT_STREAM_CHUNK_BYTES,
    error_message: str | None = None,
) -> bytes:
    """Read a binary stream in bounded chunks, raising ``ValueError`` above ``max_bytes``."""
    ...
    chunks: list[bytes] = []
    total = 0
    while True:
        read_size = min(chunk_size, (max_bytes - total) + 1)
        chunk = stream.read(read_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError(...)
        chunks.append(chunk)
    return b"".join(chunks)
```
*Apply to `smoke_probe.py`:* Copy this exact `min(chunk_size, (max_bytes - total) + 1)` pattern locally with `MAX_SMOKE_PROBE_RESPONSE_BYTES = 256 * 1024` and `_READ_CHUNK_BYTES = 64 * 1024` (do NOT import from `ets2_realism.vfs.types` so `smoke_probe.py` remains a pure zero-internal-import leaf).

**Canonical JSON byte serializer** (`src/ets2_realism/publish/local_sync.py`, lines 847-851):
```python
def serialize_local_sync_summary_bytes(summary: LocalSyncSummary) -> bytes:
    """Serialize ``LocalSyncSummary`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = summary.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```
*Apply to `smoke_probe.py`:* Mirror identically for `serialize_smoke_probe_result_bytes(result: SmokeProbeResult) -> bytes`.

---

### `src/ets2_realism/publish/steamcmd.py` [MOD] (service, batch / process-orchestration + request-response)

**Analog:** `src/ets2_realism/publish/steamcmd.py` (in-place extension)

**Imports pattern** (lines 23-30):
```python
from ets2_realism.publish._io import write_bytes_atomic
from ets2_realism.publish.totp import (
    DEFAULT_MIN_REMAINING_SECONDS,
    decode_shared_secret,
    mint_steam_totp,
)
from ets2_realism.publish.vdf import StagingLayout, parse_vdf_publishedfileid
from ets2_realism.registry.models import Season
```
*Extension:* Import `SmokeProbeResult`, `SteamWebApiPostTransport`, `query_published_file_details`, `run_post_upload_smoke_probe` (and default timeout/attempt constants if needed) from `ets2_realism.publish.smoke_probe` (safe — `smoke_probe.py` is a leaf with zero `publish.*` imports, avoiding the forbidden sibling set in `tests/test_publish_steamcmd.py:1834-1839`).

**Receipt DTO & `_validate_ok_invariants()` pattern** (lines 194-228):
```python
class SteamCmdPublishReceipt(BaseModel):
    """Sanitized, deterministic outcome receipt for a single SteamCMD Workshop upload."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    edition: Season
    auth_mode: SteamAuthMode
    layout: StagingLayout
    publishedfileid: int = Field(gt=0)
    ok: bool
    exit_code: int
    bootstrap_exit_code: int
    success_confirmed: bool
    publishedfileid_confirmed: bool
    vdf_publishedfileid_matched: bool
    auth_failure_reason: str | None = None
    error_summary: str | None = None
    payload_sha256: str | None = Field(default=None, pattern=_SHA256_PATTERN)
    package_version: str | None = Field(default=None, min_length=1)
    diagnostics: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_ok_invariants(self) -> SteamCmdPublishReceipt:
        if self.ok and (
            self.bootstrap_exit_code != 0
            or self.exit_code != 0
            or not self.success_confirmed
            or not self.publishedfileid_confirmed
            or not self.vdf_publishedfileid_matched
            or self.auth_failure_reason is not None
        ):
            raise ValueError(
                "SteamCmdPublishReceipt with ok=True requires zero exit codes, "
                "all proof flags True, and auth_failure_reason=None"
            )
        return self
```
*Extension:* Add `smoke_probe: SmokeProbeResult | None = None` (`schema_version` stays `Literal[1] = 1` for backward compatibility) and enforce `if self.ok and self.smoke_probe is not None and self.smoke_probe.strict and not self.smoke_probe.verified: raise ValueError(...)` inside `_validate_ok_invariants()`.

**`run_steamcmd_publish()` signature, upfront validation, pre-bootstrap hook, and post-shredding hook** (lines 586-665, 672-928):
- Upfront validation (lines 609-665): Validate `if strict_smoke_probe and not smoke_probe: raise ValueError("strict_smoke_probe=True requires smoke_probe=True")` alongside existing `publishedfileid` / timeout / credential / pre-run VDF checks.
- **Hook A (pre-upload capture):** Place strictly AFTER upfront validation (line 665) and strictly BEFORE `work_dir = Path(tempfile.mkdtemp(...))` (line 669), `steamcmd +quit` (line 695), and `mint_steam_totp()` (line 781). Capture `pre_time_updated: int | None` (never aborting if query fails) and record `upload_started_epoch = int(clock())`.
- **Failure early returns (lines 711, 738, 761, 818, 845, and failed upload at line 907):** Attach `smoke_probe=None` when `smoke_probe=False`, or `SmokeProbeResult(publishedfileid=publishedfileid, status="skipped", verified=False, strict=strict_smoke_probe, pre_time_updated=pre_time_updated, post_time_updated=None, attempts=0, http_status=None, steam_result=None, detail=...)` when `smoke_probe=True` (D-12).
- **Hook B (post-upload polling):** Execute strictly AFTER the `try ... finally` block (lines 675-928) has shredded `shred_targets` and removed `work_dir`, and ONLY when `steamcmd_ok` is `True` and `smoke_probe=True`. If `strict_smoke_probe and not probe_result.verified`, keep all 5 SteamCMD proof flags `True`, flip `ok = False`, and set `error_summary = f"Strict smoke probe failed ({probe_result.status}): ..."`.

---

### `src/ets2_realism/publish/local_sync.py` [MOD] (service, batch / orchestration)

**Analog:** `src/ets2_realism/publish/local_sync.py` (in-place extension)

**`LocalSyncSummary` DTO pattern** (lines 98-117):
```python
class LocalSyncSummary(BaseModel):
    """Structured outcome emitted by ``run_local_workshop_sync()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    bundle_dir: Path
    downloaded_run_id: int | None = Field(default=None, gt=0)
    target_edition: LocalSyncTarget
    layout: StagingLayout
    dry_run: bool
    force: bool
    allow_core_anomalies: bool
    gate_report: AnomalyGateReport
    editions: dict[Season, LocalSyncEditionOutcome]
    finalization: LedgerFinalizationResult | None = None
    prices_lock_updated: bool = False
    git_committed: bool = False
    git_pushed: bool = False
    ok: bool
    exit_code: Literal[0, 1, 2]
```
*Extension:* Add `smoke_probe: bool = False` and `strict_smoke_probe: bool = False` (default `False` keeps existing test fixtures constructing `LocalSyncSummary(...)` valid). Pass them on BOTH the early-return gate-blocked `LocalSyncSummary(...)` (line 604) AND the final `LocalSyncSummary(...)` (line 825).

**Upfront flag-pair guard & `run_steamcmd_publish()` forwarding** (lines 483-517, 725-746):
```python
    if git_push and not git_commit:
        raise ValueError("git_push=True requires git_commit=True")
```
*Extension:* Add `smoke_probe: bool = False`, `strict_smoke_probe: bool = False`, `smoke_probe_transport: SteamWebApiPostTransport | None = None` to `run_local_workshop_sync()` (Python default `smoke_probe=False` preserves offline unit tests per D-01), guard `if strict_smoke_probe and not smoke_probe: raise ValueError("strict_smoke_probe=True requires smoke_probe=True")`, and forward all three kwargs into `run_steamcmd_publish(...)` at lines 725-741 (which is ONLY reached for targeted, changed editions when `gate_report.allow` and `not dry_run` — guaranteeing zero HTTP requests on dry-run, blocked gate, `skipped_unchanged`, or `skipped_not_targeted`).

**Text summary rendering pattern** (lines 854-900):
```python
def render_local_sync_summary_text(summary: LocalSyncSummary) -> str:
    """Render a deterministic human-readable text summary of ``LocalSyncSummary``."""
    verdict = "OK" if summary.ok else ("BLOCKED" if summary.exit_code == 2 else "FAILED")
    lines: list[str] = [
        f"Local Workshop sync: {verdict} (exit_code={summary.exit_code})",
        (
            f"Target: {summary.target_edition} | Layout: {summary.layout} | "
            f"Dry-run: {str(summary.dry_run).lower()} | Force: {str(summary.force).lower()}"
        ),
        f"Gate verdict: {'ALLOW' if summary.gate_report.allow else 'BLOCKED'}",
    ]
    ...
    for edition in _CANONICAL_EDITIONS:
        outcome = summary.editions.get(edition)
        if outcome is None:
            continue
        item_part = (
            f" item={outcome.publishedfileid}" if outcome.publishedfileid is not None else ""
        )
        ver_part = f" version={outcome.package_version}" if outcome.package_version else ""
        err_part = f" error={outcome.error_summary}" if outcome.error_summary else ""
        lines.append(f"  - {edition}: {outcome.status}{item_part}{ver_part}{err_part}")
```
*Extension:* Append compact `smoke_probe=<status>(pre->post, attempts=<n>)` (omitted cleanly when `outcome.receipt is None or outcome.receipt.smoke_probe is None`) on edition lines while preserving existing line structure and substring contracts (`"Local Workshop sync:"`, `"dry_run_prepared"`, `"summer"`, `"winter"`, `"BLOCKED"`).

---

### `src/ets2_realism/publish/workflow_summary.py` [MOD] (utility / formatter, transform)

**Analog:** `src/ets2_realism/publish/workflow_summary.py` (in-place) + `src/ets2_realism/publish/changelog.py` (`_sanitize_markdown_inline`, lines 67-79)

**Sanitizer import & bounds constants** (`src/ets2_realism/publish/workflow_summary.py`, lines 12-32):
```python
from ets2_realism.publish.changelog import (
    _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD,  # pyright: ignore[reportPrivateUsage]
    _sanitize_markdown_inline,  # pyright: ignore[reportPrivateUsage]
)
...
_MAX_RECEIPT_FIELD_LEN: Final[int] = 160
_MAX_DIAGNOSTIC_LINE_LEN: Final[int] = 240
```

**Shared bullet formatter (`pr-body` + `alert-issue`)** (lines 198-224):
```python
def _format_receipt_summary_bullet(receipt: SteamCmdPublishReceipt) -> str:
    """Format allowlisted receipt metadata only (never raw SteamCMD logs or diagnostics)."""
    edition = _sanitize_markdown_inline(receipt.edition, max_len=_MAX_RECEIPT_FIELD_LEN)
    status = "PASS" if receipt.ok else "FAILED"
    auth_mode = _sanitize_markdown_inline(receipt.auth_mode, max_len=_MAX_RECEIPT_FIELD_LEN)
    layout = _sanitize_markdown_inline(receipt.layout, max_len=_MAX_RECEIPT_FIELD_LEN)
    parts: list[str] = [
        f"**`{edition}`** (`{status}`)",
        f"item=`{receipt.publishedfileid}`",
        f"auth=`{auth_mode}`",
        f"layout=`{layout}`",
        f"exit=`{receipt.bootstrap_exit_code}/{receipt.exit_code}`",
    ]
    if receipt.auth_failure_reason is not None:
        safe_reason = _sanitize_markdown_inline(
            receipt.auth_failure_reason,
            max_len=_MAX_RECEIPT_FIELD_LEN,
        )
        parts.append(f"auth_failure=`{safe_reason}`")
    if receipt.error_summary is not None:
        safe_error = _sanitize_markdown_inline(
            receipt.error_summary,
            max_len=_MAX_DIAGNOSTIC_LINE_LEN,
        )
        parts.append(f"summary: {safe_error}")
    return "- " + " | ".join(parts)
```

**Step summary formatter (`receipt-summary`)** (lines 572-648):
```python
    if receipt.error_summary is not None:
        safe_error = _sanitize_markdown_inline(
            receipt.error_summary,
            max_len=_MAX_DIAGNOSTIC_LINE_LEN,
        )
        lines.append(f"- **Error Summary:** {safe_error}")
```
*Extension:* Add a private helper `_format_smoke_probe_inline(probe: SmokeProbeResult) -> str` sanitizing `probe.status` (`max_len=_MAX_RECEIPT_FIELD_LEN`) and optional `probe.detail` (`max_len=_MAX_DIAGNOSTIC_LINE_LEN`) via `_sanitize_markdown_inline()`, formatting `pre->post` timestamps and `attempts`. Append to both `_format_receipt_summary_bullet()` and `render_publish_receipt_step_summary_markdown()` strictly when `receipt.smoke_probe is not None` (preserving 100% byte-identical output when `smoke_probe is None`).

---

### `src/ets2_realism/publish/__init__.py` [MOD] (barrel / exports, static config)

**Analog:** `src/ets2_realism/publish/__init__.py` (in-place, lines 1-217)

**Barrel import & RUF022 3-group `__all__` pattern** (lines 1-217):
- Import blocks sorted alphabetically by submodule (`ets2_realism.publish.smoke_probe` between `release` and `steamcmd`), with names within each import sorted in RUF022 3-group order (`ALL_CAPS` constants, `CamelCase` classes/types, `snake_case` functions).
- `__all__` sorted by `(0 if name.isupper() else (1 if name[:1].isupper() else 2), name)` — enforced by both `ruff check` (`RUF022`) and `tests/test_publish_local_sync.py:1069` / `tests/test_workflow_summary.py:194`.

---

### `src/ets2_realism/cli/publish_cmd.py` [MOD] (controller / CLI handler, request-response)

**Analog:** `src/ets2_realism/cli/publish_cmd.py` (in-place) + `src/ets2_realism/cli/_common.py` (`_emit_text_output`, `add_json_arg`)

**Standalone subcommand handler pattern (`--json` + atomic `--out` + stderr error -> exit 1)** (`src/ets2_realism/cli/publish_cmd.py`, lines 491-551):
```python
def _handle_publish_finalize_ledger(args: argparse.Namespace) -> int:
    ...
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        ...
        if as_json:
            rendered = serialize_finalization_result_bytes(result).decode("utf-8")
        else:
            rendered = ...
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish finalize-ledger failed: {exc}", file=sys.stderr)
        return 1

    return 0
```
*Apply to `_handle_publish_smoke_probe(args)` (D-03, D-04):*
- Extract `publishedfileid`, `pre_time_updated`, `max_attempts`, `timeout`, `out_path`, `as_json`.
- If `pre_time_updated is None`: run one-shot `query_published_file_details(...)` (or `run_post_upload_smoke_probe` one-shot helper) verifying `result == 1` and `time_updated > 0`.
- If `pre_time_updated is not None`: run `run_post_upload_smoke_probe(publishedfileid=..., pre_time_updated=pre_time_updated, max_attempts=max_attempts, timeout_seconds=timeout, ...)`.
- Emit via `_emit_text_output(serialize_smoke_probe_result_bytes(result).decode("utf-8") if as_json else render_smoke_probe_result_text(result), out_path=out_path, append=False)`.
- Return `0 if result.verified else 1` (and `1` on `OSError | ValueError | ValidationError`).

**Tri-state flag resolution for D-01 + D-02 on `publish local-sync` and `publish steamcmd-run`:**
- Register `--smoke-probe` / `--no-smoke-probe` with `action=argparse.BooleanOptionalAction, default=None` and `--strict-smoke-probe` with `action="store_true"` on BOTH `publish_steamcmd_run` (around line 1006) and `publish_local_sync` (around line 1199).
- Resolve via shared helper:
```python
def _resolve_smoke_probe_flags(
    raw_smoke_probe: bool | None,
    strict_smoke_probe: bool,
    *,
    default_enabled: bool,
) -> tuple[bool, bool]:
    if raw_smoke_probe is False and strict_smoke_probe:
        raise ValueError("--no-smoke-probe cannot be combined with --strict-smoke-probe")
    if strict_smoke_probe:
        return True, True
    if raw_smoke_probe is None:
        return default_enabled, False
    return raw_smoke_probe, False
```
- `publish local-sync` passes `default_enabled=True`; `publish steamcmd-run` passes `default_enabled=False` (D-01).
- In `_handle_publish_steamcmd_run` (lines 468-484): print compact smoke-probe status token in non-JSON summary line when `receipt.smoke_probe is not None`; return `0 if receipt.ok else 1`.

---

### `.github/workflows/phase-a-release.yml` [MOD] & `.github/workflows/workshop-spike.yml` [MOD] (config / CI workflow, event-driven / batch)

**Analogs:** `.github/workflows/phase-a-release.yml` (lines 374-385, 527-538) and `.github/workflows/workshop-spike.yml` (lines 182-191)

**Exact invocation pattern** (`.github/workflows/phase-a-release.yml`, lines 374-385):
```yaml
          uv run --offline ets2-realism publish steamcmd-run \
            --steamcmd "$RUNNER_TEMP/steamcmd/steamcmd.sh" \
            --vdf "$RUNNER_TEMP/workshop-vdf/workshop-summer.vdf" \
            --edition summer \
            --publishedfileid "$STEAM_ITEM_ID" \
            --auth-mode "$STEAM_AUTH_MODE" \
            --layout "$WORKSHOP_LAYOUT" \
            --release-summary dist/release_summary.json \
            --receipt-out dist/receipts/summer-receipt.json \
            --temp-root "$RUNNER_TEMP"
```
*Extension:* Append `--smoke-probe` (warn-only; NEVER `--strict-smoke-probe`) to:
1. `publish-workshop-summer` (`phase-a-release.yml:374-385`)
2. `publish-workshop-winter` (`phase-a-release.yml:527-538`)
3. `publish-sandbox` (`workshop-spike.yml:182-191`)

**Workflow contract constraints (enforced by `tests/test_publish_workflow.py`):**
- UTF-8 no-BOM, LF-only line endings (no `\r\n` or `\r`).
- Zero `${{ ... }}` interpolation inside `run:` blocks (`tests/test_publish_workflow.py:617-620`).
- Zero embedded Python snippets (`python -c`, heredocs, `python -`) (`tests/test_publish_workflow.py:621`).
- Do NOT modify `workshop-publish-alert` trigger condition in `finalize-release` (D-16: alert stays strictly on hard failures).

---

### `docs/CLI_REFERENCE.md` [MOD] (documentation, reference)

**Analog:** `docs/CLI_REFERENCE.md` (lines 28-36, 710-850) — guarded automatically by `tests/test_docs_sync.py:124-160, 299-340`

**TOC & command table pattern** (`docs/CLI_REFERENCE.md`, lines 28-36):
```markdown
- [`publish`](#publish)
  - [`publish release`](#publish-release)
  - [`publish format-summary`](#publish-format-summary)
  - [`publish gate`](#publish-gate)
  - [`publish steamcmd-prep`](#publish-steamcmd-prep)
  - [`publish steamcmd-run`](#publish-steamcmd-run)
  - [`publish finalize-ledger`](#publish-finalize-ledger)
  - [`publish local-sync`](#publish-local-sync)
```
*Extension:*
1. Add `- [\`publish smoke-probe\`](#publish-smoke-probe)` to the TOC and add a full `### \`publish smoke-probe\`` section with every registered `--*` option (`--publishedfileid`, `--pre-time-updated`, `--max-attempts`, `--timeout`, `--out`, `--json`), exit behavior (`0`/`1`), and examples.
2. Add **all three** long flags — `` `--smoke-probe` ``, `` `--no-smoke-probe` ``, AND `` `--strict-smoke-probe` `` — to the option tables of BOTH `### \`publish steamcmd-run\`` and `### \`publish local-sync\`` (because `argparse.BooleanOptionalAction` registers both `--smoke-probe` and `--no-smoke-probe` in `action.option_strings`, which `tests/test_docs_sync.py::_collect_long_flags()` scans).

---

### `tests/test_publish_smoke_probe.py` [NEW] & Modified Test Files (test)

**Analogs:**
- `tests/test_publish_steamcmd.py` (lines 1824-1865: AST purity & `__all__` check; lines 230-265: strict Pydantic `ValidationError` checks on `bool`-as-`int` and `extra="forbid"`)
- `tests/test_publish_local_sync.py` (lines 1054-1076: `publish` barrel RUF022 3-group sort order check; lines 1079-1110: `from ets2_realism.cli import main` + `capsys` CLI tests)
- `tests/test_workflow_summary.py` (lines 182-199: barrel export check; exact Markdown equality assertions)
- `tests/test_publish_workflow.py` (lines 1-130, 560-625: `_extract_job_block()`, `_extract_run_blocks()`, `_extract_embedded_python_snippets()`, UTF-8 no-BOM LF hygiene checks)

**AST purity test pattern to replicate in `tests/test_publish_smoke_probe.py`** (`tests/test_publish_steamcmd.py`, lines 1824-1865):
```python
def test_publish_steamcmd_has_no_print_logging_or_cyclic_imports() -> None:
    """Enforce zero print()/logging, AST DAG isolation, no cyclic imports, and sorted __all__."""
    assert steamcmd_module.__all__ == sorted(steamcmd_module.__all__)

    rel_path = Path("src/ets2_realism/publish/steamcmd.py")
    source = (REPO_ROOT / rel_path).read_text("utf-8")
    tree = ast.parse(source, filename=str(rel_path))

    forbidden_roots = {"logging", "httpx", "openpyxl"}
    forbidden_subpackages = {"fetch", "merge", "audit", "cli"}
    ...
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): ...
        elif isinstance(node, ast.ImportFrom) and node.module is not None: ...
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            pytest.fail(f"Domain module {rel_path} must not call print()")
```
*Apply to `tests/test_publish_smoke_probe.py`:* Assert `publish/smoke_probe.py` has ZERO `ets2_realism.*` imports (strictest leaf rule), zero `logging`/`httpx`/`openpyxl`, zero `print()`, and RUF022 3-group sorted `__all__`.

**RUF022 barrel export test pattern** (`tests/test_publish_local_sync.py`, lines 1054-1076):
```python
    assert publish_pkg.__all__ == sorted(
        publish_pkg.__all__,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
```

---

## Shared Patterns

### 1. AST DAG Isolation Walls & Domain Module Purity
**Sources:** `tests/test_cli_scaffold.py` (lines 691-740), `tests/test_publish_steamcmd.py` (lines 1824-1865)
**Apply to:** `src/ets2_realism/publish/smoke_probe.py`, `steamcmd.py`, `local_sync.py`, `workflow_summary.py`, `__init__.py`
```python
online_third_party = frozenset({"httpx", "openpyxl"})
wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})
```
- `publish/` MUST NEVER import `httpx`, `openpyxl`, `fetch`, `merge`, `audit`, `cli`, or `logging`, and MUST NEVER call `print()`.
- `publish/smoke_probe.py` imports ONLY Python stdlib + `pydantic` (zero `ets2_realism.*` imports), preventing any circular import with `steamcmd.py`, `local_sync.py`, or `workflow_summary.py`.

### 2. Frozen Strict Pydantic v2 DTOs & Canonical Sorted JSON Serialization
**Sources:** `src/ets2_realism/publish/steamcmd.py` (lines 194-228), `src/ets2_realism/publish/totp.py` (lines 37-45), `src/ets2_realism/publish/local_sync.py` (lines 847-851)
**Apply to:** `SmokeProbeResult`, `SteamCmdPublishReceipt`, `LocalSyncSummary`
```python
model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
```
```python
payload: object = obj.model_dump(mode="json")
text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
return text.encode("utf-8")
```
- Reject `bool` where `int`/`float` is expected (`isinstance(v, bool)` guard in helpers; `strict=True` in Pydantic).
- Cross-validate redundant/coupled fields in `@model_validator(mode="after")` (`SmokeProbeResult.verified == (status == "verified")`; `SteamCmdPublishReceipt.ok` vs `smoke_probe.strict` and `smoke_probe.verified`).

### 3. RUF022 3-Group `__all__` Ordering (and ASCII-Compat Note on `steamcmd.py`)
**Sources:** `src/ets2_realism/publish/__init__.py` (lines 120-217), `tests/test_publish_local_sync.py` (lines 1069-1073), `tests/test_publish_steamcmd.py` (line 1826)
**Apply to:** `src/ets2_realism/publish/smoke_probe.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/publish/steamcmd.py`
```python
key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name)
```
- `publish/__init__.py` and `publish/smoke_probe.py` MUST follow RUF022 3-group order (`ALL_CAPS` -> `CamelCase` -> `snake_case`).
- Note: `tests/test_publish_steamcmd.py:1826` asserts `steamcmd_module.__all__ == sorted(steamcmd_module.__all__)` (plain ASCII sort); avoid adding new `ALL_CAPS` exports to `steamcmd.__all__` whose first letter sorts after an existing `CamelCase` export (keep new smoke-probe constants exported from `smoke_probe.py` and `publish/__init__.py` instead).

### 4. Markdown Inline Sanitization & Zero-Leakage Telemetry
**Sources:** `src/ets2_realism/publish/changelog.py` (lines 67-79), `src/ets2_realism/publish/workflow_summary.py` (lines 12-16, 198-224)
**Apply to:** `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/publish/smoke_probe.py`
```python
def _sanitize_markdown_inline(text: str, *, max_len: int = _MAX_ALERT_DETAIL_LEN) -> str:
    """Collapse whitespace/newlines and neutralize backticks, HTML, pipes, and brackets."""
    collapsed = " ".join(text.split())
    escaped = (
        collapsed.replace("\\", "\\\\")
        .replace("`", "'")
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
- Never persist raw HTTP response body bytes or HTML error pages into `SmokeProbeResult.detail`.
- Pass every rendered `smoke_probe.status` and `smoke_probe.detail` through `_sanitize_markdown_inline()` in `workflow_summary.py`.

### 5. CLI Atomic Output & `docs/CLI_REFERENCE.md` Parity
**Sources:** `src/ets2_realism/cli/_common.py` (lines 67-80, 128-134), `tests/test_docs_sync.py` (lines 124-137)
**Apply to:** `src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`
- Emit text/JSON outputs via `_emit_text_output(rendered, out_path=out_path, append=False)` and register `--json` via `add_json_arg(...)`.
- Every `--*` long option registered on any subparser (including BOTH `--smoke-probe` and `--no-smoke-probe` generated by `argparse.BooleanOptionalAction`) MUST be documented in `docs/CLI_REFERENCE.md` to satisfy `tests/test_docs_sync.py`.

---

## No Analog Found

All 14 new and modified files have direct tracked analogs in the codebase. Note that the `urllib.request` + `_NoRedirectHandler(HTTPRedirectHandler)` + `ssl.create_default_context()` HTTP transport inside `src/ets2_realism/publish/smoke_probe.py` is the first stdlib HTTPS transport in `publish/` (no existing `urllib.request` analog exists in `src/ets2_realism/publish/`), so the planner should follow the `16-RESEARCH.md` Pattern 1 / Code Example 2 blueprint for the `urllib.request` opener/handler while matching `publish/totp.py` + `vfs/types.py` for leaf structure, DTO strictness, DI seams, and bounded chunked reading.

## Metadata

**Analog search scope:** `src/ets2_realism/publish/`, `src/ets2_realism/cli/`, `src/ets2_realism/vfs/`, `.github/workflows/`, `docs/CLI_REFERENCE.md`, `tests/` (all verified git-tracked via `git ls-files`)
**Files scanned:** 16 source/workflow/doc/test files
**Pattern extraction date:** 2026-12-27
