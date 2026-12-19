# Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike - Pattern Map

**Mapped:** 2026-12-20
**Files analyzed:** 14
**Analogs found:** 13 / 14 (1 partial — subprocess execution in `publish/steamcmd.py` has no in-repo subprocess analog; temp-file & DTO analogs provided)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/ets2_realism/publish/totp.py` | utility | transform | `src/ets2_realism/normalize/fuel.py` | role-match |
| `src/ets2_realism/publish/vdf.py` | service | file-I/O, transform | `src/ets2_realism/package/builder.py` | role-match |
| `src/ets2_realism/publish/steamcmd.py` | service | subprocess, file-I/O | `src/ets2_realism/cli/_common.py` (temp hygiene) + `src/ets2_realism/publish/ledger.py` (DTOs) | partial (no subprocess analog) |
| `src/ets2_realism/publish/gate.py` | service | transform, file-I/O | `src/ets2_realism/publish/workflow_summary.py` | exact |
| `src/ets2_realism/publish/ledger.py` | service, model | CRUD, file-I/O | `src/ets2_realism/publish/ledger.py` (in-place edit) | exact |
| `src/ets2_realism/publish/release.py` | service, model | batch, file-I/O | `src/ets2_realism/publish/release.py` (in-place edit) | exact |
| `src/ets2_realism/publish/workflow_summary.py` | utility | transform | `src/ets2_realism/publish/workflow_summary.py` (in-place edit) | exact |
| `src/ets2_realism/publish/__init__.py` | barrel | re-export | `src/ets2_realism/publish/__init__.py` (in-place edit) | exact |
| `src/ets2_realism/cli/publish_cmd.py` | controller | request-response | `src/ets2_realism/cli/publish_cmd.py` + `src/ets2_realism/cli/baseline_cmd.py` | exact |
| `.github/workflows/workshop-spike.yml` | config | event-driven | `.github/workflows/ci.yml` + `.github/workflows/phase-a-release.yml` | exact |
| `docs/WORKSHOP_PUBLISHING.md` | documentation | static | `docs/USER_GUIDE.md` | exact |
| `tests/test_publish_steamcmd.py` | test | unit, file-I/O | `tests/test_publish_ledger.py` + `tests/_fixtures.py` | role-match |
| `tests/test_publish_gate.py` | test | unit, request-response | `tests/test_workflow_summary.py` + `tests/test_publish_ledger.py` | exact |
| `tests/test_publish_workflow.py` | test | contract | `tests/test_publish_workflow.py` (in-place edit) | exact |

## Pattern Assignments

### `src/ets2_realism/publish/totp.py` (utility, transform)

**Analog:** `src/ets2_realism/normalize/fuel.py`

**Imports & module header pattern** (`src/ets2_realism/normalize/fuel.py` lines 1-11):
```python
"""Pure offline fuel price bounds, +/-25% WoW circuit breaker, and D-02 secondary grade spreads."""

from __future__ import annotations

import math
from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from pydantic import BaseModel, ConfigDict, Field
```

**Constants & strict frozen DTO pattern** (`src/ets2_realism/normalize/fuel.py` lines 25-27, 57-65):
```python
MIN_EUR_PER_LITER: Final[float] = 0.01
MAX_EUR_PER_LITER: Final[float] = 5.00
MAX_WOW_JUMP_RATIO: Final[float] = 0.25


class FuelNormalizationResult(BaseModel):
    """Result of D-02/D-06 offline fuel normalization and circuit-breaker evaluation."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    accepted: bool
    entry: CountryFuelLockEntry
    alerts: list[LockAlert] = Field(default_factory=list)
```

**Apply to `publish/totp.py`:** Pure stdlib (`base64`, `hashlib`, `hmac`, `math`, `struct`, `time`), `Final` constants (`STEAM_TOTP_ALPHABET`, `STEAM_TOTP_DIGITS`, `STEAM_TOTP_PERIOD_SECONDS`, `DEFAULT_MIN_REMAINING_SECONDS`), strict frozen `SteamTotpResult(BaseModel)`, injectable `clock: Callable[[], float]` / `sleeper: Callable[[float], None]` for deterministic offline testing, zero `print()`/`logging`, never echo secret bytes/strings in `ValueError` messages, and `RUF022`-sorted `__all__`.

---

### `src/ets2_realism/publish/vdf.py` (service, file-I/O + transform)

**Analog:** `src/ets2_realism/package/builder.py` (ZIP packing & path containment) + `src/ets2_realism/publish/ledger.py` (symlink/junction guards & UTF-8 no-BOM LF writes)

**Deterministic ZIP & path containment pattern** (`src/ets2_realism/package/builder.py` lines 80-115):
```python
def ensure_contained(target: Path, root: Path) -> Path:
    """Verify ``target`` resolves strictly beneath ``root`` (preventing traversal/unsafe clean)."""
    resolved_root = root.resolve()
    resolved_target = target.resolve()
    if resolved_target == resolved_root or not resolved_target.is_relative_to(resolved_root):
        raise ValueError(f"Target path {target} escapes root directory {root}")
    return resolved_target


def write_deterministic_zip(zip_path: Path, entries: Mapping[str, bytes]) -> str:
    """Write entries into a byte-deterministic ZIP archive and return its SHA-256 hex digest."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_path in sorted(entries):
            clean_path = validate_rel_path(rel_path)
            zinfo = zipfile.ZipInfo(filename=clean_path, date_time=ZIP_FIXED_TIMESTAMP)
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zinfo.create_system = ZIP_UNIX_SYSTEM
            zinfo.external_attr = ZIP_FILE_EXTERNAL_ATTR
            zf.writestr(
                zinfo,
                entries[rel_path],
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=ZIP_COMPRESS_LEVEL,
            )
    return hashlib.sha256(zip_path.read_bytes()).hexdigest()
```

**Symlink/junction rejection & clean walk pattern** (`src/ets2_realism/publish/ledger.py` lines 60-99):
```python
def _is_dir_junction(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False


# Inside directory walk:
for dirpath_str, dirnames, filenames in os.walk(workshop_dir, followlinks=False):
    cur_dir = Path(dirpath_str)
    for dname in list(dirnames):
        dpath = cur_dir / dname
        if dpath.is_symlink() or _is_dir_junction(dpath):
            raise ValueError(
                f"Symlinks or directory junctions are not allowed in Workshop payload: {dpath}"
            )
```

**Offline SCS Workshop validation call pattern** (`src/ets2_realism/publish/release.py` lines 250-256):
```python
workshop_report = validate_workshop_package(
    built.workshop_dir, baseline_dir=resolved_baseline_dir
)
if not workshop_report.ok:
    validation_errors.extend(
        _format_validation_failures(edition, "workshop", workshop_report)
    )
```

**Apply to `publish/vdf.py`:**
- Reuse `write_deterministic_zip()` from `ets2_realism.package.builder` for `--layout zip` staging (`versions.sii` + `universal.zip`), and `validate_workshop_package()` from `ets2_realism.validate.workshop` on the staged `contentfolder` before emitting `workshop.vdf` (both imports are AST-DAG permitted from `publish/`).
- Enforce inverse containment check (`not vdf_path.resolve().is_relative_to(contentfolder.resolve())`) so `workshop.vdf` is strictly outside `contentfolder`.
- Emit UTF-8 no-BOM LF `.vdf` bytes with strictly 4 keys (`appid`, `publishedfileid`, `contentfolder`, `changenote`), rejecting `publishedfileid <= 0` and non-LF control chars, keeping literal LF inside `"changenote"`, and enforcing `len(changenote.encode("utf-8")) <= 8_000`.

---

### `src/ets2_realism/publish/steamcmd.py` (service, subprocess + file-I/O)

**Analog:** `src/ets2_realism/cli/_common.py` (crash-safe temp file lifecycle) + `src/ets2_realism/publish/ledger.py` (strict frozen Pydantic DTOs & JSON serialization). *Note: no subprocess runner analog exists in `src/ets2_realism/`; use `13-RESEARCH.md` Pattern 3 for `subprocess.run` + `0600` shredding + secret scrubbing.*

**Crash-safe temp file & `finally:` cleanup pattern** (`src/ets2_realism/cli/_common.py` lines 46-65):
```python
def _write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            with contextlib.suppress(OSError):
                tmp_path.unlink()
        raise
```

**Strict Pydantic receipt & canonical JSON serialization pattern** (`src/ets2_realism/publish/ledger.py` lines 25-45, 149-153):
```python
class PublishedEditionState(BaseModel):
    """Per-edition canonical release state stored inside ``state/published.json``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    anchor_date: str = Field(pattern=_ISO_DATE_PATTERN)
    ...
    payload_sha256: str = Field(pattern=_SHA256_PATTERN)


def serialize_ledger_bytes(ledger: PublishedLedger) -> bytes:
    """Serialize ``PublishedLedger`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = ledger.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```

**Apply to `publish/steamcmd.py`:**
- Define strict frozen `SteamCmdPublishReceipt(BaseModel)` (`ConfigDict(strict=True, frozen=True, extra="forbid")`) with `Literal["totp", "config_vdf"]`, `Literal["dir", "zip"]`, `Season`, `publishedfileid: int`, `ok: bool`, `exit_code: int`, `success_confirmed: bool`, `publishedfileid_confirmed: bool`, optional `payload_sha256` / `package_version`, and `diagnostics: list[str]`.
- Keep `subprocess.run` injectable (e.g., `runner: SubprocessRunner = subprocess.run`) plus injectable `clock`/`sleeper` and `on_dynamic_secret: Callable[[str], None] | None = None` callback (so `cli/publish_cmd.py` emits `::add-mask::<code>` while `publish/steamcmd.py` remains 100% free of `print()`/`logging`).
- Write `0600` temp `+runscript` in `$RUNNER_TEMP` (or OS tempdir) and `0600` `config.vdf` inside an isolated `0700` temp `HOME`/`XDG_DATA_HOME`; zero-overwrite (`b"\x00" * size` + `flush()`) and `unlink()` every secret file in `finally:`.

---

### `src/ets2_realism/publish/gate.py` (service, transform + file-I/O)

**Analog:** `src/ets2_realism/publish/workflow_summary.py` (plain JSON `fetch_summary.json` loading & alert classification without importing `fetch/`) + `src/ets2_realism/validate/models.py` (`ValidationReport`).

**DAG-safe `fetch_summary.json` loading & typed reader pattern** (`src/ets2_realism/publish/workflow_summary.py` lines 36-85):
```python
def load_fetch_summary_json(path: Path) -> dict[str, object]:
    """Load and validate ``dist/fetch_summary.json`` as a JSON object."""
    raw_obj: object = json.loads(path.read_text("utf-8"))
    if not isinstance(raw_obj, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return cast(dict[str, object], raw_obj)


def _read_int(
    data: Mapping[str, object],
    key: str,
    *,
    fallback_key: str | None = None,
    default: int = 0,
) -> int:
    if key in data:
        raw = data[key]
        resolved_key = key
    elif fallback_key is not None and fallback_key in data:
        raw = data[fallback_key]
        resolved_key = fallback_key
    else:
        return default

    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"Expected integer for {resolved_key!r}, got {type(raw).__name__}")
    return raw


def _read_alerts(data: Mapping[str, object]) -> list[Mapping[str, object]]:
    raw_alerts = data.get("alerts", [])
    if not isinstance(raw_alerts, list):
        raise ValueError(f"Expected list for 'alerts', got {type(raw_alerts).__name__}")
    alerts: list[Mapping[str, object]] = []
    for idx, item in enumerate(cast(list[object], raw_alerts)):
        if not isinstance(item, Mapping):
            raise ValueError(f"Expected mapping for alerts[{idx}], got {type(item).__name__}")
        alerts.append(cast(Mapping[str, object], item))
    return alerts


def _is_extended_fx_warning(alert: Mapping[str, object]) -> bool:
    return (
        _alert_str(alert, "severity", "").lower() == "warning"
        and _alert_str(alert, "code", "").startswith("fx_")
        and _alert_str(alert, "scope", "") in EXTENDED_GLOBAL_CURRENCIES
    )
```

**Bundled Core registry imports (AST-DAG legal from `publish/`)** (`src/ets2_realism/publish/changelog.py` lines 7-13 & `src/ets2_realism/normalize/fuel.py` lines 44-52):
```python
from ets2_realism.normalize.currencies import (
    CORE_REFERENCE_FX_RATES,
    EXTENDED_GLOBAL_CURRENCIES,
    VANILLA_36_ISO2S,
)
from ets2_realism.normalize.fuel import SEEDED_LOCKFILE_SOURCES
from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.validate.models import ValidationReport
```

**Apply to `publish/gate.py`:**
- NEVER import `ets2_realism.fetch` (enforced by `tests/test_cli_scaffold.py:706-722`). Reuse `load_fetch_summary_json()` from `ets2_realism.publish.workflow_summary`.
- Count Core-36 runtime fallbacks from `fetch_summary.json` fallback alert codes unioned with optional `prices.lock.json` Core entries where `entry.fallback_used is True and entry.source not in SEEDED_LOCKFILE_SOURCES` (avoiding the 7 seeded Core entries false-block trap).
- Load Offline SCS Validator reports via `ValidationReport.model_validate_json(...)` and block on any `not report.ok` or `error_count > 0` or `warning_count > 0` or non-empty `issues`.

---

### `src/ets2_realism/publish/ledger.py` (service + model, CRUD + file-I/O) — MODIFIED

**Analog:** `src/ets2_realism/publish/ledger.py` (in-place modification) + `src/ets2_realism/cli/_common.py` (atomic write pattern)

**Existing ledger model & serialization pattern** (`src/ets2_realism/publish/ledger.py` lines 25-45, 149-172):
```python
class PublishedEditionState(BaseModel):
    """Per-edition canonical release state stored inside ``state/published.json``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    anchor_date: str = Field(pattern=_ISO_DATE_PATTERN)
    baseline_game_version: str = Field(min_length=1)
    country_count: int = Field(ge=1)
    file_count: int = Field(ge=1)
    package_version: str = Field(min_length=1)
    payload_sha256: str = Field(pattern=_SHA256_PATTERN)
    snapshot_sha256: str = Field(pattern=_SHA256_PATTERN)


class PublishedLedger(BaseModel):
    """Locked D-11 ``schema_version: 1`` release ledger tracking editions independently."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    editions: dict[Season, PublishedEditionState] = Field(default_factory=dict)
```

**Apply to `publish/ledger.py`:**
- Preserve `PublishedLedger.schema_version: Literal[1] = 1` and all existing functions untouched.
- Add `LedgerFinalizationResult(BaseModel)` (strict frozen) and `finalize_published_ledger(...)` accepting `PublishedLedger`, `PhaseAReleaseSummary` (or per-edition candidate states to avoid circular imports — note: `release.py` already imports `ledger.py`, so either accept `Mapping[Season, PublishedEditionState]` / protocol or keep `finalize_published_ledger` cleanly cycle-free!).
- Use atomic temp+`os.replace` write (matching `_write_bytes_atomic` from `cli/_common.py` lines 46-65, without importing `cli/` since `tests/test_cli_scaffold.py:761` forbids domain modules importing `ets2_realism.cli`).

---

### `src/ets2_realism/publish/release.py` (service + model, batch + file-I/O) — MODIFIED

**Analog:** `src/ets2_realism/publish/release.py` (in-place modification)

**Existing `EditionReleaseResult` & `new_ledger_editions` construction** (`src/ets2_realism/publish/release.py` lines 55-70, 311-348):
```python
class EditionReleaseResult(BaseModel):
    """Structured Phase A release outcome for a single seasonal edition."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    changed: bool
    snapshot_changed: bool = False
    package_version: str = Field(min_length=1)
    previous_package_version: str | None
    payload_sha256: str = Field(pattern=_SHA256_PATTERN)
    snapshot_sha256: str = Field(pattern=_SHA256_PATTERN)
    workshop_dir: Path
    local_zip_path: Path
    snapshot_path: Path
    changelog_path: Path | None
    validation_ok: bool
```

**Apply to `publish/release.py`:**
- Add backward-compatible optional field `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult` (default `None` so existing `tests/test_workflow_summary.py:76-159` fixtures keep passing without breaking).
- Populate `candidate_state` inside `run_phase_a_release()` for both `summer` and `winter` editions (even when `write_state=False`) using the exact `PublishedEditionState(...)` built in lines 313-328, so `publish finalize-ledger` can operate purely from `dist/release_summary.json` + receipts.

---

### `src/ets2_realism/publish/workflow_summary.py` (utility, transform) — MODIFIED

**Analog:** `src/ets2_realism/publish/workflow_summary.py` (in-place modification)

**Sanitized step-summary rendering pattern** (`src/ets2_realism/publish/workflow_summary.py` lines 151-175):
```python
def render_fetch_step_summary_markdown(fetch_data: Mapping[str, object]) -> str:
    """Render the Phase A fetch step-summary Markdown with sanitized alert rollups."""
    ...
    lines = [
        "### Phase A Fetch Summary",
        "",
        f"- **EU Core Tier 1 Feeds Succeeded / Failed:** `{eu_ok}` / `{eu_fail}`",
        ...
    ]
    alert_bullets = _render_alert_bullets(alerts)
    if alert_bullets:
        lines.extend(["", "#### Circuit-Breaker & Staleness Alerts", *alert_bullets])
    return "\n".join(lines) + "\n"
```

**Apply to `publish/workflow_summary.py`:**
- Add `render_publish_receipt_step_summary_markdown(receipt: SteamCmdPublishReceipt) -> str` using `_sanitize_markdown_inline()` on all dynamic diagnostic strings, returning UTF-8 LF Markdown ending with `\n`, and export in `RUF022`-sorted `__all__`.

---

### `src/ets2_realism/publish/__init__.py` (barrel, re-export) — MODIFIED

**Analog:** `src/ets2_realism/publish/__init__.py` (in-place modification, lines 1-45)

**Barrel re-export & `RUF022` alphabetical `__all__` pattern** (`src/ets2_realism/publish/__init__.py` lines 28-45):
```python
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
```
*Reminder:* `tests/test_workflow_summary.py:166` explicitly asserts `publish_pkg.__all__ == sorted(publish_pkg.__all__)` (and `ruff` enforces `RUF022`). Keep `__all__` strictly sorted!

---

### `src/ets2_realism/cli/publish_cmd.py` (controller, request-response) — MODIFIED

**Analog:** `src/ets2_realism/cli/publish_cmd.py` (in-place) + `src/ets2_realism/cli/baseline_cmd.py` (`0`/`2`/`1` exit codes) + `src/ets2_realism/cli/validate_cmd.py` (`--json` reporting)

**Handler error-handling & JSON emission pattern** (`src/ets2_realism/cli/publish_cmd.py` lines 90-100):
```python
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: Phase A release failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = summary.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0
```

**POSIX `0` / `2` / `1` exit-code convention pattern** (`src/ets2_realism/cli/baseline_cmd.py` lines 651-670):
```python
    except (
        OSError,
        ValueError,
        ValidationError,
        ...
    ) as exc:
        print(f"error: baseline diff failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        ...
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        _print_diff_summary(diff_report, readiness)

    has_readiness_issues = readiness is not None and not readiness.ok
    if fail_on_drift and (diff_report.has_actionable_drift or has_readiness_issues):
        return 2
    return 0
```

**Subparser registration pattern** (`src/ets2_realism/cli/publish_cmd.py` lines 155-274):
```python
def register_publish_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``publish`` subcommand group."""
    publish_parser = subparsers.add_parser("publish", ...)
    publish_parser.set_defaults(handler=_make_help_handler(publish_parser))
    publish_subparsers = publish_parser.add_subparsers(
        dest="publish_command",
        metavar="SUBCOMMAND",
    )
```

**Apply to `cli/publish_cmd.py`:**
- Keep existing `release` and `format-summary` subcommands intact (extending `format-summary --mode` with `"spike-summary"` or `"receipt-summary"` if used by `workshop-spike.yml`).
- Register 4 new subcommands: `gate` (exit `0`=allow, `2`=blocked, `1`=error, supporting `--json` and `--out`), `steamcmd-prep`, `steamcmd-run` (wiring `::add-mask::` stdout callback when `GITHUB_ACTIONS=true`), and `finalize-ledger`.
- Use `_emit_text_output()`, `_write_bytes_atomic()`, `add_baseline_dir_arg()`, `add_prices_lock_arg()`, and `add_json_arg()` from `ets2_realism.cli._common`.

---

### `.github/workflows/workshop-spike.yml` (config, event-driven)

**Analog:** `.github/workflows/ci.yml` (read-only permissions & checkout hygiene) + `.github/workflows/phase-a-release.yml` (SHA-pinned Actions, `env:` input passing, `publish format-summary`)

**Read-only checkout & pinned Actions header pattern** (`.github/workflows/ci.yml` lines 10-30):
```yaml
permissions:
  contents: read

jobs:
  quality:
    runs-on: ubuntu-latest
    timeout-minutes: 15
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

**Injection-safe `env:` input & artifact upload pattern** (`.github/workflows/phase-a-release.yml` lines 27-28, 60-64, 110-124):
```yaml
    env:
      FORCE_RUN: ${{ inputs.force_run }}
...
      - name: Publish fetch alert summary to step summary
        run: |
          set -euo pipefail
          if [ -n "${GITHUB_STEP_SUMMARY:-}" ] && [ -f dist/fetch_summary.json ]; then
            uv run --offline ets2-realism publish format-summary --mode step-summary --fetch-summary dist/fetch_summary.json --out "$GITHUB_STEP_SUMMARY" --append
          fi
...
      - name: Upload validated Phase A release artifacts
        uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4
```

**Apply to `.github/workflows/workshop-spike.yml`:**
- Active `workflow_dispatch:` (`edition`, `layout`, `auth_mode`) + commented-out daily `# schedule:` / `#   - cron: "0 9 * * *"`; zero `pull_request` / `pull_request_target`.
- 2-job secret isolation: `build-and-validate` (zero secrets) -> `publish-sandbox` (`environment: workshop-sandbox`), both with `persist-credentials: false`, top-level `permissions: { contents: read }`, zero `git add`/`commit`/`push`.
- All 4 Actions pinned to verified 40-char SHAs (including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4`), zero `${{` inside any `run:`, zero inline Python, UTF-8 no-BOM LF.
- Upload ONLY sanitized receipt JSON (`dist/receipts/workshop-spike-receipt.json`); never upload `$HOME/Steam`, `$RUNNER_TEMP`, or `workshop.vdf`.

---

### `docs/WORKSHOP_PUBLISHING.md` (documentation, static)

**Analog:** `docs/USER_GUIDE.md`

**Runbook structure & CLI style pattern** (`docs/USER_GUIDE.md` lines 1-45, 76-95):
- Clear H1 title + concise overview paragraph + horizontal-rule separated numbered H2 sections.
- Compact Markdown tables for comparing workflows/options (e.g., Local SCS Workshop Uploader `421800` vs Local `steamcmd` CLI vs Optional Cloud `workshop-sandbox` Spike).
- Blockquote `> **Important:**` callouts for safety warnings (preserving live Workshop items on `76561198446171414`, backing up `Documents\SCS Workshop Uploader\mod_items_data.sii` before clearing it).
- Copy-pasteable fenced `bash` / `pwsh` blocks noting standalone `ets2-realism ...` vs source-checkout `uv run --offline ets2-realism ...`.
- UTF-8 no-BOM LF formatting and zero GPL/licensed third-party strings (must pass `ets2-realism audit taint`).

---

### `tests/test_publish_steamcmd.py` (test, unit + mocked subprocess integration)

**Analog:** `tests/test_publish_ledger.py` + `tests/_fixtures.py`

**Shared fixture reuse & workshop cloning pattern** (`tests/test_publish_ledger.py` lines 1-31, 80-95):
```python
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from ets2_realism.package import BuiltEditionPaths
...
from tests._fixtures import (
    BASELINE_DIR,
    ICONS_DIR,
    LAWS_DIR,
    MAPPINGS_PATH,
    SESSION_PACKAGE_VERSION,
    clone_workshop,
)
```

**Apply to `tests/test_publish_steamcmd.py`:**
- Reuse `session_core_editions` + `clone_workshop()` + `BASELINE_DIR` + `REPO_ROOT / "CHANGELOG_SUMMER.md"` (real 56.8 KB file) from `tests/_fixtures.py` rather than rebuilding editions repeatedly.
- Test `publish/totp.py`, `publish/vdf.py`, `publish/steamcmd.py`, and CLI `main(["publish", "steamcmd-prep", ...])` / `main(["publish", "steamcmd-run", ...])` with injectable subprocess fakes, `capsys`, `monkeypatch`, and `tmp_path`.
- Guard POSIX `0o600` mode-bit assertions with `if os.name == "posix":` while verifying `chmod(0o600)` invocation and overwrite-before-unlink deletion on all OSes (Windows + Linux).

---

### `tests/test_publish_gate.py` (test, unit + CLI integration)

**Analog:** `tests/test_workflow_summary.py` + `tests/test_publish_ledger.py`

**Payload builder & CLI `main()` + `capsys` test pattern** (`tests/test_workflow_summary.py` lines 40-120, 412-435):
```python
def _sample_fetch_summary_payload() -> dict[str, object]:
    return {
        "eu_tier1_feeds_succeeded": 9,
        "eu_tier1_feeds_failed": 1,
        ...
        "alerts": [...],
    }

def test_cli_publish_format_summary_step_summary_happy_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps(_sample_fetch_summary_payload()), encoding="utf-8")

    rc = main(["publish", "format-summary", "--mode", "step-summary", ...])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.err == ""
```

**Apply to `tests/test_publish_gate.py`:**
- Mirror `_sample_fetch_summary_payload()` and `_sample_release_summary_payload()` builders.
- Assert committed `REPO_ROOT / "state" / "prices.lock.json"` passes `publish gate` (`rc == 0`) with healthy `fetch_summary.json` (verifying 7 seeded Core entries do NOT false-block), while 7 live Core fallbacks, Core `±25%` jumps, Core FX errors, unrecovered EC WOB outage, or any validator error/warning returns `rc == 2`, and corrupt/missing JSON returns `rc == 1`.
- Cover `finalize-ledger` partial-publish recovery (Summer `ok=True`, Winter `ok=False` -> only Summer advances in `state/published.json`), duplicate/mismatched receipt rejection, selective changelog promotion, and `render_publish_receipt_step_summary_markdown()`.

---

### `tests/test_publish_workflow.py` (test, contract verification) — MODIFIED

**Analog:** `tests/test_publish_workflow.py` (in-place modification)

**Universal workflow contract & per-workflow guard pattern** (`tests/test_publish_workflow.py` lines 107-153, 391-425):
```python
def test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene() -> None:
    workflow_paths = sorted(WORKFLOWS_DIR.glob("*.y*ml"))
    ...
    workflow_names = {p.name for p in workflow_paths}
    assert workflow_names >= {"ci.yml", "phase-a-release.yml", "osm-speed-audit.yml"}
    ...
    # Read-only checkouts MUST set persist-credentials: false and MUST NOT grant contents: write
    for ro_path in (CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH):
        ro_text = ro_path.read_text("utf-8")
        assert "persist-credentials: false" in ro_text
        assert "contents: write" not in ro_text
```

**Apply to `tests/test_publish_workflow.py`:**
- Add `WORKSHOP_SPIKE_WORKFLOW_PATH = WORKFLOWS_DIR / "workshop-spike.yml"` to `workflow_names` and the read-only checkout tuple `(CI_WORKFLOW_PATH, OSM_AUDIT_WORKFLOW_PATH, WORKSHOP_SPIKE_WORKFLOW_PATH)`.
- Add dedicated test functions verifying `workshop-spike.yml`: UTF-8 no-BOM LF, zero PR triggers, dormant commented cron, `environment: workshop-sandbox` isolated strictly to `publish-sandbox` (`build-and-validate` has zero Steam secret/tool references), native `steamcmd_linux.tar.gz`, zero third-party SteamCMD Actions/Docker, zero `set -x` / raw log uploads, zero Git writes, and `docs/WORKSHOP_PUBLISHING.md` presence/hygiene.

---

## Shared Patterns

### AST DAG Isolation Wall (`publish/`)
**Source:** `tests/test_cli_scaffold.py` lines 694-765
**Apply to:** All files under `src/ets2_realism/publish/`
```python
online_third_party = frozenset({"httpx", "openpyxl"})
wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})
# Also universal walls:
# - No domain subpackage may import `ets2_realism.audit` or `ets2_realism.cli`.
```
- **Permitted internal imports for `publish/`:** `baseline/`, `normalize/`, `package/`, `paths.py`, `registry/`, `sii/`, `validate/`, `vfs/`.
- **Forbidden imports for `publish/`:** `fetch/`, `merge/`, `audit/`, `cli/`, `httpx`, `openpyxl`.

### Strict Frozen Pydantic v2 Models & Zero Domain I/O Side Effects
**Source:** `src/ets2_realism/publish/ledger.py` lines 25-45, `src/ets2_realism/validate/models.py` lines 15-37
**Apply to:** All new/modified domain modules in `src/ets2_realism/publish/`
```python
class ExampleModel(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
```
- Never call `print()` or use `logging` inside `src/ets2_realism/publish/*.py`; return frozen models or invoke explicit callbacks (`on_dynamic_secret`) provided by `src/ets2_realism/cli/publish_cmd.py`.
- Keep every module's `__all__` strictly sorted alphabetically (`RUF022`).

### Deterministic UTF-8 No-BOM LF Serialization & Atomic Writes
**Source:** `src/ets2_realism/publish/ledger.py` lines 149-165, `src/ets2_realism/cli/_common.py` lines 46-83
**Apply to:** `publish/vdf.py`, `publish/steamcmd.py`, `publish/ledger.py`, `publish/gate.py`, `cli/publish_cmd.py`, `.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md`
```python
payload: object = model.model_dump(mode="json")
text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
raw = text.encode("utf-8")
```
- Every emitted file (`.vdf`, `.json`, `.md`, `.yml`) MUST be UTF-8 without BOM, LF-only (`\n`, never `\r\n`), ending with a trailing `\n`.

### CLI Error Handling & Exit Codes
**Source:** `src/ets2_realism/cli/publish_cmd.py` lines 90-100, `src/ets2_realism/cli/baseline_cmd.py` lines 651-670
**Apply to:** All new subcommand handlers in `src/ets2_realism/cli/publish_cmd.py`
```python
try:
    ...
except (OSError, ValueError, ValidationError) as exc:
    print(f"error: <subcommand> failed: {exc}", file=sys.stderr)
    return 1
```
- Use exit code `0` for success/allow, `1` for runtime/parse/I/O errors, and `2` for policy block/pause (`publish gate`, matching `baseline diff --fail-on-drift`).

### GitHub Actions Security & Hygiene Contract
**Source:** `tests/test_publish_workflow.py` lines 107-153
**Apply to:** `.github/workflows/workshop-spike.yml`
- Every `uses:` pinned to a 40-char commit SHA (`^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+...@[0-9a-f]{40}`).
- Zero `${{` inside any `run:` block (pass all inputs/secrets through `env:`).
- Zero inline Python (`python -c`, `python -`, heredocs) — invoke `uv run --offline ets2-realism ...` CLI subcommands instead.
- Read-only workflows MUST set `permissions: { contents: read }` and `persist-credentials: false` on every `actions/checkout`.

## No Analog Found

Files (or core behaviors) with no close existing analog (planner should use `13-RESEARCH.md` patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/ets2_realism/publish/steamcmd.py` (subprocess & secret scrubbing core) | service | subprocess, file-I/O | No existing module in `src/ets2_realism/` spawns external CLI binaries via `subprocess.run`, creates `0600` temp `+runscript` / isolated `0700` `HOME` dirs, shreds secret files in `finally:`, or scrubs stdout/stderr tokens. Follow `13-RESEARCH.md` Pattern 3 & Security Domain for subprocess/shredding/scrubbing, and copy DTO/temp-file hygiene from `publish/ledger.py` and `cli/_common.py`. |

## Metadata

**Analog search scope:** `src/ets2_realism/publish/`, `src/ets2_realism/cli/`, `src/ets2_realism/package/`, `src/ets2_realism/validate/`, `src/ets2_realism/normalize/`, `.github/workflows/`, `docs/`, `tests/`
**Files scanned:** 16 tracked source/workflow/doc/test files (all verified via `git ls-files`)
**Pattern extraction date:** 2026-12-20
