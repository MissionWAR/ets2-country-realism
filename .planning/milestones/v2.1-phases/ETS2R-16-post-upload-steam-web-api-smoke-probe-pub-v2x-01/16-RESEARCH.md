# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) - Research

**Researched:** 2026-12-27
**Domain:** Read-only Python stdlib HTTPS Steam Web API (`ISteamRemoteStorage/GetPublishedFileDetails/v1/`) smoke probing, pre-TOTP / post-upload SteamCMD hook integration, sanitized telemetry rendering, CLI flag/subcommand design, and opt-in Cloud Phase B workflow forwarding
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
### 1. CLI Defaults, Flag Interactions & Standalone Command (`PROBE-03`)
- **D-01:** Default `ets2-realism publish local-sync` CLI to `--smoke-probe` enabled (warn-only; operators can disable with `--no-smoke-probe` via `argparse.BooleanOptionalAction`), while defaulting low-level `ets2-realism publish steamcmd-run` CLI (and Python defaults on `run_steamcmd_publish()` / `run_local_workshop_sync()`) to `smoke_probe=False` (opt-in via `--smoke-probe`) so existing low-level callers and offline unit/CLI tests remain strictly offline unless enabled.
- **D-02:** Reject contradictory `--no-smoke-probe` combined with `--strict-smoke-probe` as a validation error (exit code `1`); passing `--strict-smoke-probe` without `--no-smoke-probe` implicitly enables `--smoke-probe` on both `publish local-sync` and `publish steamcmd-run`.
- **D-03:** Implement standalone `ets2-realism publish smoke-probe` supporting single-item lookup via required `--publishedfileid <id>`, optional `--pre-time-updated <unix_epoch>` to poll with bounded retries until `post_time_updated > pre_time_updated`, optional `--max-attempts` and `--timeout`, plus `--json` and `--out` (matching existing `publish` subcommand conventions).
- **D-04:** Return POSIX exit code `0` from standalone `ets2-realism publish smoke-probe` when the item is verified/readable (`result == 1` with `time_updated > 0` in one-shot mode, or `post_time_updated > pre_time_updated` when `--pre-time-updated` is supplied), and exit code `1` on stale timestamp, `result == 9` (`inaccessible_or_private`), or any API/network/validation failure.

### 2. Pure Stdlib Probe, Polling Budget, Clock-Skew Fallback & Error Policy (`PROBE-01`)
- **D-05:** Implement `src/ets2_realism/publish/smoke_probe.py` as a pure stdlib leaf (`urllib.request`, `urllib.parse`, `ssl.create_default_context()`, `json`, `time`, and `pydantic` only; zero `httpx`, `fetch`, `merge`, `audit`, `cli`, `logging`, or `print()`), enforcing an exact `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` allowlist, blocking all HTTP `3xx` redirects via a custom `HTTPRedirectHandler`, capping response body reads at `<= 256 KiB` via bounded chunked reads, and exposing injectable `transport`, `clock`, and `sleeper` callables for fast offline unit tests.
- **D-06:** Default post-upload polling to **`5` attempts** with exponential backoff delays **`[3, 6, 12, 24]` seconds** (`45s` total sleep budget) and **`10.0s` per-request socket timeout**; pre-upload baseline capture uses `1` attempt with the same `10.0s` timeout and never aborts the upload if the pre-query fails.
- **D-07:** When pre-upload baseline capture fails (`pre_time_updated is None`), proceed with the upload and evaluate post-upload `post_time_updated` using a clock-skew-tolerant fallback: confirm `verified` if `post_time_updated >= upload_started_epoch - 120`, otherwise classify as `baseline_unavailable` (warns by default; fails under `--strict-smoke-probe`).
- **D-08:** Classify HTTP `200` responses with Steam inner `result == 9` (or missing `time_updated` on private/hidden/not-found items) immediately on attempt `1` as `inaccessible_or_private` (fail-fast with zero wasted retry polling; warns by default and fails under `--strict-smoke-probe`).
- **D-09:** Retry transient HTTP `429` / `5xx` responses, socket timeouts, and transient connection errors within the same `5`-attempt budget (honoring bounded numeric `Retry-After` headers clamped to the remaining backoff budget on `429`/`503`), and fail-fast without retrying on non-`429` HTTP `4xx`, rejected `3xx` redirects, oversized responses (`> 256 KiB`), invalid JSON, or mismatched `publishedfileid`.

### 3. Pre-TOTP Timing, Strict-Mode Receipt & Ledger Semantics (`PROBE-02`)
- **D-10:** In `publish/steamcmd.py::run_steamcmd_publish()`, capture pre-upload `time_updated` strictly **before** `steamcmd +quit` bootstrap and 30-second TOTP minting (`mint_steam_totp()`), and run post-upload polling **only** after the 5-part SteamCMD receipt check succeeds (never executing on `--dry-run`, `skipped_unchanged`, `skipped_not_targeted`, or failed SteamCMD uploads).
- **D-11:** Define frozen strict `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra="forbid")`) with 6 explicit statuses (`verified`, `stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`, `skipped`), boolean `verified` and `strict` fields, and allowlisted sanitized telemetry (`publishedfileid`, `pre_time_updated`, `post_time_updated`, `attempts`, `http_status`, `steam_result`, `detail`), attached as optional `smoke_probe: SmokeProbeResult | None = None` on `SteamCmdPublishReceipt` (`schema_version: Literal[1] = 1`). — **Reversibility:** costly — `SteamCmdPublishReceipt` JSON schema is consumed by `publish/ledger.py`, `publish/workflow_summary.py`, `publish/local_sync.py`, and Phase 17 ProMods sync.
- **D-12:** Leave `SteamCmdPublishReceipt.smoke_probe = None` when smoke probing is disabled (preserving legacy/disabled v2.0 receipt parity), and attach `SmokeProbeResult(status="skipped", ...)` (preserving any captured `pre_time_updated`) when smoke probing was enabled on a run whose SteamCMD upload failed before post-upload polling.
- **D-13:** In warn-by-default mode (`strict_smoke_probe=False`), keep `SteamCmdPublishReceipt.ok = True` even when post-upload smoke probing warns (`stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`) so confirmed uploads still advance `state/published.json` without rollback or duplicate re-uploads; under `--strict-smoke-probe` (`strict_smoke_probe=True`), flip `SteamCmdPublishReceipt.ok = False` (retaining all 5 SteamCMD proof flags `True` and setting `error_summary = "Strict smoke probe failed: ..."`) so both CLI exit code `1` is returned and `finalize_published_ledger()` blocks advancing that edition.
- **D-14:** Enforce the strict-probe invariant inside `SteamCmdPublishReceipt._validate_ok_invariants()` (rejecting `ok=True` whenever `smoke_probe is not None and smoke_probe.strict and not smoke_probe.verified`), and record `smoke_probe: bool = False` and `strict_smoke_probe: bool = False` on `LocalSyncSummary` for self-describing JSON/text reporting.

### 4. Summary Telemetry & Cloud Phase B Workflow Wiring (`PROBE-03`)
- **D-15:** Render compact, sanitized, allowlisted smoke-probe telemetry (`status`, `pre -> post` delta, `attempts`, sanitized detail; omitted cleanly when `smoke_probe is None`) across all 4 summary surfaces: `render_publish_receipt_step_summary_markdown()` (`receipt-summary`), `_format_receipt_summary_bullet()` (used by both `pr-body` and `alert-issue`), and `render_local_sync_summary_text()` + `LocalSyncSummary` JSON.
- **D-16:** Do NOT open or keep open the `workshop-publish-alert` GitHub issue on warn-only smoke-probe warnings in `.github/workflows/phase-a-release.yml`; keep `workshop-publish-alert` strictly for hard failures (blocked anomaly gate, failed SteamCMD job, or failed receipt including strict smoke-probe failure).
- **D-17:** Forward `--smoke-probe` (warn-only) unconditionally to `ets2-realism publish steamcmd-run` in both `publish-workshop-summer` and `publish-workshop-winter` inside `.github/workflows/phase-a-release.yml` and in `publish-sandbox` inside `.github/workflows/workshop-spike.yml` (exercising fail-fast `result == 9` `inaccessible_or_private` telemetry on hidden sandbox items without failing the run), while passing all `tests/test_publish_workflow.py` security and contract gates.

### the agent's Discretion
- Exact helper function names, internal `urllib.request` opener/handler structure, and sanitized `detail` message phrasing inside `src/ets2_realism/publish/smoke_probe.py` (subject to zero secret/HTML leakage and `basedpyright` strict compliance).
- Exact Markdown/text formatting of the compact smoke-probe line/token inside `workflow_summary.py` and `local_sync.py` (subject to `_sanitize_markdown_inline()` bounds and clean omission when `smoke_probe is None`).
- Plan decomposition and wave ordering (e.g., leaf `smoke_probe.py` + tests → `steamcmd.py` + `workflow_summary.py` + `local_sync.py` wiring → `cli/publish_cmd.py` + workflows + contract tests).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 16 scope. (Windows `.ps1`/`.cmd` `-StrictSmokeProbe` launcher wiring is already scheduled in Phase 17 `PMSYNC-05`, and `phase-a-release.yml` `curl` retry flags are already scheduled in Phase 18 `PY314-03`.)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PROBE-01 | Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` (`urllib.request` + `ssl.create_default_context()`, no-redirect handler, strict `https://api.steampowered.com/` allowlist, bounded response read, injectable transport/sleeper, zero new PyPI deps, preserving `publish/ -/-> {httpx, fetch}` AST DAG wall) queries `ISteamRemoteStorage/GetPublishedFileDetails/v1/` without API keys to capture pre-upload `time_updated` and poll post-upload with bounded backoff until `post_time_updated > pre_time_updated` (handling `result == 9` hidden items, HTTP `429`/5xx, timeouts, and clock-skew fallback cleanly) | Architecture Pattern 1, Steamworks Web API request/response contract, `_NoRedirectHandler`, bounded 64 KiB chunked reader capped at `256 KiB`, `Retry-After` budget clamping, and `SmokeProbeResult` frozen strict DTO. |
| PROBE-02 | `publish/steamcmd.py` captures pre-upload `time_updated` before `steamcmd +quit` and 30s TOTP minting, runs post-upload polling only after a confirmed 5-part SteamCMD receipt (skipping on `--dry-run` / `skipped_unchanged`), attaches optional `smoke_probe: SmokeProbeResult \| None = None` to `SteamCmdPublishReceipt` (`schema_version: 1` backward-compatible), warns by default without rolling back confirmed uploads, and hard-fails edition/exit code `1` only when `--strict-smoke-probe` is set | Architecture Pattern 2 (`run_steamcmd_publish()` pre-bootstrap capture, immediate secret shredding in `finally:`, post-shred polling only on 5-part receipt `ok`, `_validate_ok_invariants()` strict-probe guard, `skipped` status on failed upload, and `finalize_published_ledger()` compatibility). |
| PROBE-03 | Sanitized smoke-probe telemetry renders in `publish/workflow_summary.py` and `publish/local_sync.py` text/JSON/Markdown summaries; operators can run standalone `ets2-realism publish smoke-probe`, pass `--smoke-probe`/`--no-smoke-probe` and `--strict-smoke-probe` to `publish local-sync` and `publish steamcmd-run`, and opt-in Cloud Phase B (`phase-a-release.yml` / `workshop-spike.yml`) forwards `--smoke-probe` cleanly | Architecture Patterns 3–5 (`BooleanOptionalAction(default=None)` tri-state flag resolution for D-01/D-02, `_format_smoke_probe_inline()` across all 4 summary surfaces, workflow `--smoke-probe` forwarding, `docs/CLI_REFERENCE.md` + `tests/test_docs_sync.py` parity). |
</phase_requirements>

## Summary

Phase 16 is a cleanly bounded, zero-new-dependency addition to `src/ets2_realism/publish/`, `src/ets2_realism/cli/publish_cmd.py`, `.github/workflows/{phase-a-release,workshop-spike}.yml`, and `docs/CLI_REFERENCE.md`. All architectural walls, DTO conventions, AST purity tests, workflow contract gates, and documentation sync guards have been verified directly against repository HEAD (`Python 3.12.13`, `Pydantic 2.14.3`, `pytest 9.2.0`, `ruff 0.17.5`, `basedpyright 1.40.2` `[VERIFIED: .venv]`).

The core technical design rests on three load-bearing properties: (1) `src/ets2_realism/publish/smoke_probe.py` is a pure stdlib + `pydantic` leaf with **zero** imports from `ets2_realism.*`, `httpx`, `openpyxl`, `logging`, or `print()`, natively satisfying `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` and `tests/test_publish_steamcmd.py::test_publish_steamcmd_has_no_print_logging_or_cyclic_imports`; (2) `run_steamcmd_publish()` captures `pre_time_updated` strictly **before** `steamcmd +quit` and `mint_steam_totp()`, shreds ephemeral `0600` runscript/`config.vdf` files immediately in `finally:`, and only then runs bounded post-upload polling if the 5-part SteamCMD receipt passed; and (3) CLI option parsing uses `argparse.BooleanOptionalAction` with `default=None` on both `publish local-sync` and `publish steamcmd-run` so D-01's divergent defaults (`True` on `local-sync`, `False` on `steamcmd-run`) and D-02's contradiction guard (`--no-smoke-probe` + `--strict-smoke-probe` rejected with exit `1`, while bare `--strict-smoke-probe` implicitly enables probing) are both exact and unambiguous.

**Primary recommendation:** Build in three clean vertical waves — (1) pure stdlib leaf `publish/smoke_probe.py` + `tests/test_publish_smoke_probe.py`, (2) `publish/steamcmd.py`, `publish/local_sync.py`, `publish/workflow_summary.py`, and `publish/__init__.py` wiring + unit/receipt/summary tests, and (3) `cli/publish_cmd.py` (`publish smoke-probe` + flags), `.github/workflows/{phase-a-release,workshop-spike}.yml` (`--smoke-probe`), `docs/CLI_REFERENCE.md` sync, and full contract/AST/docs-sync verification.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Unauthenticated Steam Web API HTTPS `POST` (`GetPublishedFileDetails/v1/`), redirect blocking, bounded `256 KiB` read, backoff & `Retry-After` clamping | `publish/smoke_probe.py` (pure stdlib leaf) | — | Keeps network I/O isolated from `httpx`/`fetch/`, avoids circular imports in `publish/`, and provides an injectable transport/clock/sleeper seam for offline unit tests. |
| Pre-TOTP baseline capture, immediate secret shredding, post-upload polling trigger, strict-mode receipt `ok` gating & invariant enforcement | `publish/steamcmd.py` (SteamCMD execution layer) | `publish/ledger.py` (receipt consumer) | Owns the exact lifecycle around `steamcmd +quit` and `mint_steam_totp()`, ensuring zero TOTP window erosion and keeping `finalize_published_ledger()` unchanged because strict failure flips `receipt.ok = False`. |
| Local multi-edition orchestration, `--dry-run` / `skipped_unchanged` bypass, and local text/JSON summary telemetry | `publish/local_sync.py` (local orchestration layer) | `publish/steamcmd.py` | Only invokes `run_steamcmd_publish()` for targeted changed editions when `not dry_run` and `gate_report.allow`, guaranteeing zero probe HTTP calls on dry-run or no-op runs. |
| Sanitized Markdown rendering (`receipt-summary`, `pr-body`, `alert-issue`) | `publish/workflow_summary.py` (summary presentation layer) | `publish/changelog.py` (`_sanitize_markdown_inline`) | Centralizes allowlisted, inline-sanitized rendering across all GitHub Actions outputs without leaking raw HTTP payloads or SteamCMD diagnostics. |
| CLI subcommand/flag parsing (`publish smoke-probe`, `--smoke-probe`/`--no-smoke-probe`, `--strict-smoke-probe`), exit code mapping, and atomic `--out` | `cli/publish_cmd.py` (top-of-DAG CLI layer) | `cli/_common.py` | Owns CLI default divergence (D-01), contradictory flag rejection (D-02), and stdout/file emission while domain modules remain `print()`-free. |
| Opt-in Cloud Phase B & hidden-item sandbox `--smoke-probe` invocation and alert-issue gating | `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | `tests/test_publish_workflow.py` | Forwards warn-only `--smoke-probe` in CI while preserving job-scoped secrets and keeping `workshop-publish-alert` strictly on hard failures (D-16, D-17). |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `urllib.request`, `urllib.parse`, `urllib.error`, `ssl` | Python `3.12.13` (`>=3.12` floor) `[VERIFIED: .venv]` | Unauthenticated HTTPS `POST` to `api.steampowered.com` with `ssl.create_default_context()`, custom `HTTPRedirectHandler`, and bounded chunked reads | Zero new PyPI deps; natively preserves `publish/ -/-> {httpx, fetch}` AST DAG wall `[VERIFIED: tests/test_cli_scaffold.py:694-712]`. |
| `pydantic` | `2.14.3` (`>=2.14,<3` locked) `[VERIFIED: .venv, pyproject.toml:15]` | Frozen strict DTO `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra="forbid")`) and `SteamCmdPublishReceipt` invariant validation | Matches every DTO in `publish/` (`SteamCmdPublishReceipt`, `LocalSyncSummary`, `SteamTotpResult`) `[VERIFIED: src/ets2_realism/publish/steamcmd.py:194-228]`. |
| Python stdlib `argparse` (`BooleanOptionalAction`), `json`, `math`, `time` | Python `3.12.13` `[VERIFIED: .venv]` | `--smoke-probe`/`--no-smoke-probe` CLI toggles, canonical sorted JSON serialization, finite timeout validation, deterministic `clock`/`sleeper` injection | Standard repo CLI & serialization conventions `[VERIFIED: src/ets2_realism/cli/publish_cmd.py]`. |

### Supporting (Existing In-Repo Helpers)
| Module / Symbol | Path | Purpose | When to Use |
|-----------------|------|---------|-------------|
| `_sanitize_markdown_inline()` | `src/ets2_realism/publish/changelog.py:67-79` `[VERIFIED]` | Collapses whitespace and escapes `\`, `` ` ``, `<`, `>`, `|`, `[`, `]` with bounded length | Used in `publish/workflow_summary.py` when rendering `smoke_probe.status` and `smoke_probe.detail`. |
| `_emit_text_output()` & `add_json_arg()` | `src/ets2_realism/cli/_common.py:67-80, 128-134` `[VERIFIED]` | Atomic UTF-8 no-BOM LF file/stdout writing and `--json` flag registration | Used by `_handle_publish_smoke_probe()` and `register_publish_parser()` in `cli/publish_cmd.py`. |
| `mint_steam_totp()` `clock`/`sleeper` injection pattern | `src/ets2_realism/publish/totp.py:109-115` `[VERIFIED]` | Injectable `Callable[[], float]` / `Callable[[float], None]` defaults (`time.time` / `time.sleep`) | Replicated identically in `publish/smoke_probe.py` and forwarded from `run_steamcmd_publish()`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Stdlib `urllib.request` in `publish/smoke_probe.py` | `httpx` in `fetch/steam_api.py` + DI callback | Locked out by D-05 and `wall_specs["publish"]` (`publish/ -/-> {httpx, fetch}`); forces every `steamcmd.py` caller to wire a `fetch/` adapter for one 15-line POST. |
| Local `64 KiB` bounded reader in `smoke_probe.py` | Importing `vfs.types.read_stream_bounded` | Local 10-line chunked reader keeps `smoke_probe.py` 100% free of internal `ets2_realism.*` imports (matching `_io.py` and `totp.py`). |

**Installation:**
None — Phase 16 installs **zero** external packages; `pyproject.toml` dependencies and `uv.lock` remain untouched (`0` GPL/third-party changes).

## Package Legitimacy Audit

Not applicable — Phase 16 installs zero external PyPI packages (`uv.lock` is frozen). All dependencies are Python 3.12+ standard library modules and already-locked `pydantic==2.14.3` `[VERIFIED: .venv]`.

## Architecture Patterns

### System Architecture Diagram

```text
  [Operator / CI Workflow]
     │  publish smoke-probe | publish local-sync | publish steamcmd-run
     ▼
  [cli/publish_cmd.py]
     │  1. Resolve BooleanOptionalAction(default=None):
     │     - local-sync: default True; steamcmd-run: default False
     │     - reject (--no-smoke-probe + --strict-smoke-probe) -> exit 1
     │     - bare --strict-smoke-probe -> implicitly enables smoke_probe=True
     ▼
  [publish/local_sync.py] (for local-sync only)
     │  - Gate blocked (exit 2) / --dry-run / skipped_unchanged / skipped_not_targeted
     │      ──▶ ZERO HTTP requests to api.steampowered.com
     │  - Targeted changed edition (not dry_run):
     ▼
  [publish/steamcmd.py::run_steamcmd_publish]
     │  1. Upfront validation (IDs, timeouts, credentials, pre-run VDF publishedfileid)
     │  2. If smoke_probe=True:
     │     [HOOK A: Pre-Upload Baseline] ──▶ publish/smoke_probe.py (1 attempt, 10s timeout)
     │       POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/
     │       -> pre_time_updated (int | None); NEVER aborts upload on failure
     │  3. Record upload_started_epoch = int(clock())
     │  4. try:
     │       a. steamcmd +quit bootstrap
     │       b. mint_steam_totp() (30s window completely untouched!)
     │       c. steamcmd +runscript (workshop_build_item)
     │     finally:
     │       d. Unconditionally shred 0600 runscript & config.vdf + rmtree(work_dir)
     │  5. Evaluate 5-part SteamCMD proof (steamcmd_ok)
     │     ├─ If NOT steamcmd_ok:
     │     │    smoke_probe=False -> receipt.smoke_probe = None
     │     │    smoke_probe=True  -> SmokeProbeResult(status="skipped", pre_time_updated=...)
     │     └─ If steamcmd_ok AND smoke_probe=True:
     │        [HOOK B: Post-Upload Polling] ──▶ publish/smoke_probe.py
     │          5 attempts, backoff=[3,6,12,24]s (45s cap), Retry-After clamped
     │          ├─ result == 9 / missing time_updated -> fail-fast "inaccessible_or_private"
     │          ├─ non-429 4xx / 3xx / >256 KiB / bad JSON / ID mismatch -> fail-fast "api_error"
     │          ├─ 429 / 5xx / timeout / connection error -> retry up to 5 attempts
     │          ├─ pre != None: post > pre -> "verified", else retry -> "stale_timestamp"
     │          └─ pre == None: post >= upload_started_epoch - 120 -> "verified",
     │                          else retry -> "baseline_unavailable"
     │  6. Apply Strictness Policy:
     │     ├─ verified == True OR strict == False -> receipt.ok stays True (ledger advances)
     │     └─ verified == False AND strict == True -> receipt.ok = False,
     │        error_summary = "Strict smoke probe failed: ...", 5 proof flags stay True
     │        (CLI exit 1 + finalize_published_ledger() blocks advancing edition)
     ▼
  [Telemetry Consumers]
     ├─ publish/workflow_summary.py (receipt-summary, pr-body, alert-issue)
     ├─ publish/local_sync.py (LocalSyncSummary JSON + render_local_sync_summary_text)
     └─ .github/workflows/{phase-a-release,workshop-spike}.yml (--smoke-probe warn-only)
```

### Recommended Project Structure

```text
src/ets2_realism/
├── publish/
│   ├── __init__.py            # [MOD] Re-export smoke_probe symbols in strict RUF022 3-group order
│   ├── smoke_probe.py         # [NEW] Pure stdlib + pydantic leaf (0 internal ets2_realism imports)
│   ├── steamcmd.py            # [MOD] SmokeProbeResult field on receipt, _validate_ok_invariants, pre/post hooks
│   ├── local_sync.py          # [MOD] smoke_probe/strict_smoke_probe wiring + summary flags & text token
│   └── workflow_summary.py    # [MOD] Compact sanitized smoke_probe rendering in receipt-summary & bullets
└── cli/
    └── publish_cmd.py         # [MOD] New `publish smoke-probe` + flags on `local-sync` and `steamcmd-run`

.github/workflows/
├── phase-a-release.yml        # [MOD] Append --smoke-probe to Summer & Winter publish steamcmd-run
└── workshop-spike.yml         # [MOD] Append --smoke-probe to publish-sandbox publish steamcmd-run

docs/
└── CLI_REFERENCE.md           # [MOD] Sync TOC + `publish smoke-probe` + new flags on `local-sync` & `steamcmd-run`

tests/
├── test_publish_smoke_probe.py # [NEW] Unit, security, retry, pre/post timing, strict/warn & CLI tests
├── test_publish_steamcmd.py   # [MOD] Strict-probe receipt invariant + legacy v2.0 JSON compat tests
├── test_publish_local_sync.py # [MOD] Local-sync smoke-probe wiring, dry-run/skip 0-HTTP, CLI flags
├── test_workflow_summary.py   # [MOD] Sanitized smoke_probe rendering across all 3 Markdown surfaces
└── test_publish_workflow.py   # [MOD] Assert --smoke-probe forwarding & warn-only alert isolation
```

### Pattern 1: Pure Stdlib Leaf (`publish/smoke_probe.py`) — Exact Allowlist, No-Redirect, Bounded Read & Transport Seam

**What:** Encapsulate the unauthenticated `POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` call (`Content-Type: application/x-www-form-urlencoded`, body `itemcount=1&publishedfileids[0]=<id>`) `[CITED: partner.steamgames.com/doc/webapi/ISteamRemoteStorage]` behind a typed transport protocol returning `(http_status, headers, body_bytes)`.

**Verified In-Repo Constraints:**
- `tests/test_cli_scaffold.py:694-712` `[VERIFIED: tests/test_cli_scaffold.py:694-712]` enforces:
  ```python
  online_third_party = frozenset({"httpx", "openpyxl"})
  wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})
  ```
- `tests/test_publish_steamcmd.py:1832-1839` `[VERIFIED: tests/test_publish_steamcmd.py:1832-1839]` enforces:
  ```python
  forbidden_roots = {"logging", "httpx", "openpyxl"}
  forbidden_subpackages = {"fetch", "merge", "audit", "cli"}
  forbidden_publish_siblings = {
      "ets2_realism.publish.ledger",
      "ets2_realism.publish.release",
      "ets2_realism.publish.gate",
      "ets2_realism.publish.workflow_summary",
  }
  ```
- Therefore, keeping `publish/smoke_probe.py` completely free of `ets2_realism.*` imports (only stdlib + `pydantic`) prevents any circular import with `steamcmd.py`, `local_sync.py`, or `workflow_summary.py`, and satisfies every AST gate automatically.

**Hardening Details:**
1. **Strict Endpoint Validation:** Parse `url` with `urllib.parse.urlsplit(url)` and require `scheme == "https"`, `netloc.lower() == "api.steampowered.com"`, `path == "/ISteamRemoteStorage/GetPublishedFileDetails/v1/"`, `query == ""`, `fragment == ""`, `username is None`, `password is None`, `port is None`. Enforce this BEFORE invoking either the default stdlib transport or an injected transport.
2. **No-Redirect Handler:** Subclass `urllib.request.HTTPRedirectHandler` overriding `redirect_request`, `http_error_301`, `http_error_302`, `http_error_303`, `http_error_307`, and `http_error_308` to raise a module-private `_RedirectBlockedError(code)` (so `build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()), _NoRedirectHandler())` replaces Python's default redirect handler and NEVER follows any `3xx` response). Also treat any injected transport returning `300 <= status <= 399` as a fail-fast `api_error` with `http_status=status`.
3. **Bounded Chunked Read (`<= 256 KiB`):** Check numeric `Content-Length` header if present (`> 256 * 1024` -> abort before reading), then read in `64 KiB` chunks checking `total += len(chunk); if total > MAX_SMOKE_PROBE_RESPONSE_BYTES: raise _ResponseTooLargeError(...)`. Also enforce `len(body) > MAX_SMOKE_PROBE_RESPONSE_BYTES` after any injected `transport(...)` call.
4. **Zero-Secret Request:** Send ONLY `Content-Type: application/x-www-form-urlencoded`, `Accept: application/json`, and `User-Agent: ets2-country-realism-smoke-probe`. Never attach `Authorization`, `Cookie`, or Steam API key query/body fields.
5. **`Retry-After` Clamping (D-09):** On HTTP `429` or `503`, inspect response headers case-insensitively for `Retry-After`. If it parses as a finite non-negative number (integer or decimal seconds; ignore HTTP-date strings or garbage gracefully), compute `sleep_seconds = min(max(scheduled_delay, retry_after_secs), remaining_budget)` and decrement `remaining_budget` so total sleep across all retries NEVER exceeds the `45.0s` default schedule budget (`sum((3.0, 6.0, 12.0, 24.0))`).
6. **Sanitized `detail` Field:** Collapse whitespace and strip control chars / truncate to `<= 200` chars; emit structured human-readable summaries (e.g., `"HTTP 503 from Steam Web API after 5 attempts"`, `"Steam Web API returned result=9 (item hidden, private, or not found)"`) — NEVER copy raw response body bytes or HTML error pages into `detail`.

### Pattern 2: Pre-TOTP Capture, Post-Shred Polling & Strict-Mode Receipt Semantics (`publish/steamcmd.py`)

**What:** Extend `SteamCmdPublishReceipt` (`src/ets2_realism/publish/steamcmd.py:194-228` `[VERIFIED]`) with `smoke_probe: SmokeProbeResult | None = None` (`schema_version: Literal[1] = 1`) and wire pre-bootstrap + post-shred hooks into `run_steamcmd_publish()` (`src/ets2_realism/publish/steamcmd.py:591-928` `[VERIFIED]`).

**Exact Verified `SteamCmdPublishReceipt` Fields & Invariant (`src/ets2_realism/publish/steamcmd.py:194-228` `[VERIFIED]`):**
```python
class SteamCmdPublishReceipt(BaseModel):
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
    smoke_probe: SmokeProbeResult | None = None  # NEW (default None -> v2.0 JSON compat)
```

**Critical Execution Ordering inside `run_steamcmd_publish()`:**
1. Validate upfront inputs (including rejecting `strict_smoke_probe=True` when `smoke_probe=False` via `ValueError("strict_smoke_probe=True requires smoke_probe=True")`, mirroring `local_sync.py:415`'s `git_push`/`git_commit` guard `[VERIFIED: src/ets2_realism/publish/local_sync.py:415-416]`).
2. **Pre-upload capture (Hook A):** If `smoke_probe=True`, query `GetPublishedFileDetails/v1/` (`1` attempt, `10.0s` timeout) **before** creating `work_dir`, **before** `steamcmd +quit`, and **before** `mint_steam_totp()`. Capture `pre_time_updated: int | None` (never aborting if the query fails or returns `result == 9`), then record `upload_started_epoch = int(clock())` right before SteamCMD bootstrap begins.
3. Run `steamcmd +quit` -> `mint_steam_totp()` -> `steamcmd +runscript` inside `try ... finally` where `finally:` **unconditionally shreds** `runscript` and `config.vdf` files and removes `work_dir` BEFORE post-upload polling starts! (Security win: secret files are zeroed and unlinked immediately after SteamCMD exits, not kept on disk during up to 45s of post-upload HTTP polling.)
4. If SteamCMD failed at bootstrap or upload (timeout, `OSError`, non-zero exit, missing `Success.`, ID mismatch, VDF mismatch):
   - When `smoke_probe=False`: return receipt with `smoke_probe=None` (byte-identical to v2.0).
   - When `smoke_probe=True`: return receipt with `smoke_probe=SmokeProbeResult(publishedfileid=publishedfileid, status="skipped", verified=False, strict=strict_smoke_probe, pre_time_updated=pre_time_updated, post_time_updated=None, attempts=0, http_status=None, steam_result=None, detail="Skipped post-upload smoke probe because SteamCMD upload did not succeed.")` (D-12).
5. If `steamcmd_ok` is `True` and `smoke_probe=True`:
   - Execute `run_post_upload_smoke_probe(...)` after `finally:` completes.
   - If `strict_smoke_probe and not probe_result.verified`: keep all 5 SteamCMD proof flags `True`, set `ok = False`, and set `error_summary = f"Strict smoke probe failed ({probe_result.status}): {probe_result.detail}"` (or concise message without duplicating `None`).
   - Otherwise keep `ok = True` (warn-by-default; `finalize_published_ledger()` in `src/ets2_realism/publish/ledger.py:258-274` `[VERIFIED]` automatically advances `state/published.json` for `receipt.ok == True` and retains/records `failed_editions` for `receipt.ok == False` with zero changes needed to `ledger.py`!).

### Pattern 3: `BooleanOptionalAction(default=None)` Tri-State Flag Resolution (`cli/publish_cmd.py`)

**What:** Register `--smoke-probe` / `--no-smoke-probe` using `action=argparse.BooleanOptionalAction, default=None` on **both** `publish local-sync` and `publish steamcmd-run`, paired with `--strict-smoke-probe` (`action="store_true"`).

**Why `default=None` is Essential for D-01 + D-02:**
If `publish steamcmd-run` used `default=False`, `args.smoke_probe` would be `False` both when the user omitted the flag AND when the user explicitly passed `--no-smoke-probe`, making it impossible to distinguish valid `--strict-smoke-probe` (implicitly enables smoke probing) from contradictory `--no-smoke-probe --strict-smoke-probe` (must fail with exit `1`).

With `default=None`:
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
- `publish local-sync` calls `_resolve_smoke_probe_flags(args.smoke_probe, args.strict_smoke_probe, default_enabled=True)`.
- `publish steamcmd-run` calls `_resolve_smoke_probe_flags(args.smoke_probe, args.strict_smoke_probe, default_enabled=False)`.
- Note: `BooleanOptionalAction` registers both `"--smoke-probe"` and `"--no-smoke-probe"` in `action.option_strings`, which `tests/test_docs_sync.py:130-137` (`_collect_long_flags`) `[VERIFIED]` scans automatically — so both flags MUST appear in `docs/CLI_REFERENCE.md`!

### Pattern 4: Sanitized Allowlisted Telemetry Across All 4 Summary Surfaces (`workflow_summary.py` & `local_sync.py`)

**What:** Add a small helper formatting `SmokeProbeResult` using only allowlisted fields (`status`, `pre_time_updated`, `post_time_updated`, `attempts`, sanitized `detail`), omitted completely when `smoke_probe is None` (preserving 100% byte-identity for existing v2.0 tests).

**Verified Surfaces (`src/ets2_realism/publish/workflow_summary.py` & `local_sync.py` `[VERIFIED]`):**
1. **`render_publish_receipt_step_summary_markdown(receipt)`** (`workflow_summary.py:576-651`): When `receipt.smoke_probe is not None`, append one clean bullet:
   - e.g., ``- **Smoke Probe:** `verified` (pre=`1700000000` -> post=`1700000120`, attempts=`2`, strict=`false`)`` (plus sanitized `detail` via `_sanitize_markdown_inline(..., max_len=_MAX_DIAGNOSTIC_LINE_LEN)` when non-empty and status != `"verified"` or always when present).
2. **`_format_receipt_summary_bullet(receipt)`** (`workflow_summary.py:198-224` — automatically feeds BOTH `render_release_pr_body_markdown()` and `render_publish_alert_issue_markdown()`): When `receipt.smoke_probe is not None`, append compact segment `smoke_probe=\`{status}\` ({delta}, attempts={attempts})` (all text passed through `_sanitize_markdown_inline()`).
3. **`LocalSyncSummary` JSON** (`local_sync.py:98-117`): Add `smoke_probe: bool = False` and `strict_smoke_probe: bool = False` (defaults `False` so existing test fixtures constructing `LocalSyncSummary(...)` directly stay green without edits); per-edition `outcome.receipt.smoke_probe` serializes automatically via Pydantic.
4. **`render_local_sync_summary_text(summary)`** (`local_sync.py:854-900`): Append compact `smoke_probe=<status>(pre->post, attempts=<n>)` on each edition line where `outcome.receipt is not None and outcome.receipt.smoke_probe is not None` (omitted when `smoke_probe is None`). Optionally show `Smoke probe: enabled|disabled` (or `strict`) on the header line without breaking existing assertions (`"Local Workshop sync:"`, `"dry_run_prepared"`, `"summer"`, `"winter"`, `"BLOCKED"`).

### Pattern 5: Opt-In Cloud Phase B & Hidden-Item Sandbox Workflow Forwarding

**What:** Append `--smoke-probe` (warn-only; NO `--strict-smoke-probe`) to the three `ets2-realism publish steamcmd-run` invocations:
1. `.github/workflows/phase-a-release.yml:354-366` (`publish-workshop-summer`) `[VERIFIED]`
2. `.github/workflows/phase-a-release.yml:507-519` (`publish-workshop-winter`) `[VERIFIED]`
3. `.github/workflows/workshop-spike.yml:177-187` (`publish-sandbox`) `[VERIFIED]`

**Why Alert Gating Needs Zero YAML Changes (D-16):**
In `.github/workflows/phase-a-release.yml:740-747` `[VERIFIED]`, the `workshop-publish-alert` issue upsert triggers strictly on:
```yaml
needs.build-and-validate.outputs.gate_allowed != 'true' ||
needs.publish-workshop-summer.result == 'failure' ||
needs.publish-workshop-winter.result == 'failure'
```
Because warn-only `--smoke-probe` keeps `receipt.ok == True` and exits `0`, warn-only warnings never flip the job to `failure`, never open/retain `workshop-publish-alert`, and still surface sanitized `smoke_probe` telemetry in `GITHUB_STEP_SUMMARY` (`receipt-summary`) and the Release PR body (`pr-body`).

### Anti-Patterns to Avoid
- **Importing `httpx` or `ets2_realism.fetch` in `publish/smoke_probe.py`:** Immediately breaks `test_phase5_ast_dag_isolation_walls` (`wall_specs["publish"]`).
- **Using `urllib.request.urlopen()` directly without a custom `HTTPRedirectHandler`:** Python's default opener silently follows HTTP `301`/`302`/`307`/`308` redirects, enabling SSRF bypasses off `api.steampowered.com`.
- **Calling `resp.read()` without a byte cap:** A misbehaving proxy/response could allocate unbounded memory; always read in `64 KiB` chunks capped at `256 KiB`.
- **Running post-upload polling inside `try:` before `finally:` shreds secret files:** Leaves ephemeral `0600` runscript/`config.vdf` on disk during up to 45s of network backoff. Always shred in `finally:` first, then poll.
- **Calling `pre-upload` probe after `mint_steam_totp()`:** A 10s socket timeout after minting eats 1/3 of the 30-second Steam Guard TOTP window. Always pre-probe before `steamcmd +quit`.
- **Hardcoding `smoke_probe=True` on `run_steamcmd_publish()` / `run_local_workshop_sync()` Python defaults:** Would break offline unit tests in `tests/test_publish_steamcmd.py` and `tests/test_publish_local_sync.py` by attempting real network calls.
- **Using `print()` or `logging` in `publish/smoke_probe.py`:** Violates domain module purity conventions enforced across `publish/` tests.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| TLS certificate verification | Custom socket/SSL context ignoring certs or hand-rolled CA bundles | `ssl.create_default_context()` | Uses OS/system trust store, enforces hostname verification (`check_hostname=True`) and `CERT_REQUIRED` by default. |
| CLI `--flag` / `--no-flag` pairs | Manual mutually exclusive `add_argument("--smoke-probe")` + `add_argument("--no-smoke-probe")` | `argparse.BooleanOptionalAction` with `default=None` | Standard Python 3.9+ stdlib action, auto-registers both option strings cleanly and integrates with `tests/test_docs_sync.py` introspection. |
| Markdown inline escaping | Ad-hoc `.replace()` calls in `workflow_summary.py` | Existing `publish/changelog.py::_sanitize_markdown_inline()` `[VERIFIED]` | Already battle-tested for `\`, `` ` ``, `<`, `>`, `|`, `[`, `]`, whitespace collapsing, and backslash-safe truncation. |
| Atomic CLI `--out` writing | Raw `Path.write_text()` | Existing `cli/_common.py::_emit_text_output()` `[VERIFIED]` | Enforces UTF-8 no-BOM LF normalization and sibling-temp `os.replace()` atomicity. |
| Strict JSON DTO validation | Manual `dict` validation | Frozen strict Pydantic v2 `BaseModel` (`ConfigDict(strict=True, frozen=True, extra="forbid")`) | Rejects `bool`-as-`int` coercions, unknown keys, and inconsistent `ok=True` receipts on `model_validate_json()`. |

**Key insight:** Every helper needed for Phase 16 already exists in Python 3.12 stdlib or in `publish/`/`cli/_common.py`; the only new code is the tightly scoped `smoke_probe.py` leaf and its wiring seams.

## Common Pitfalls

### Pitfall 1: `urllib.request.build_opener()` Redirect & Error Handling Quirks
**What goes wrong:** Passing a non-subclass handler to `build_opener()` leaves Python's default `HTTPRedirectHandler` active; or calling `opener.open()` lets HTTP `4xx`/`5xx` raise `urllib.error.HTTPError` instead of returning a response object, which must still be closed and have its headers (`Retry-After`) inspected without reading unbounded error HTML.
**Why it happens:** In Python's `urllib.request`, `OpenerDirector` only replaces a default handler if the supplied handler is a subclass of that default handler (`HTTPRedirectHandler`), and `HTTPDefaultErrorHandler` raises `HTTPError` for status codes `>= 400` (and for `3xx` once `redirect_request` returns `None`).
**How to avoid:** Subclass `urllib.request.HTTPRedirectHandler` overriding `redirect_request` and `http_error_301/302/303/307/308` to raise `_RedirectBlockedError(code)`; wrap `opener.open(req, timeout=timeout)` in `try ... except urllib.error.HTTPError as exc:` capturing `exc.code` and `dict(exc.headers.items())` and closing `exc` cleanly WITHOUT copying raw HTML body bytes into `SmokeProbeResult.detail`.
**Warning signs:** Unit test with a `302` response silently retries or follows redirect instead of failing fast with `api_error`.

### Pitfall 2: `BooleanOptionalAction` Default Masking D-02 Contradiction
**What goes wrong:** Setting `default=True` on `local-sync` or `default=False` on `steamcmd-run` makes `--strict-smoke-probe` alone indistinguishable from `--no-smoke-probe --strict-smoke-probe` on `steamcmd-run`.
**Why it happens:** `BooleanOptionalAction` overwrites `args.smoke_probe` with `True`/`False`, so a `False` default looks identical to an explicit `--no-smoke-probe`.
**How to avoid:** Use `action=argparse.BooleanOptionalAction, default=None` on both subcommands and resolve defaults explicitly in `_resolve_smoke_probe_flags()` (Pattern 3 above).
**Warning signs:** `main(["publish", "steamcmd-run", ..., "--strict-smoke-probe"])` fails with contradiction error OR `--no-smoke-probe --strict-smoke-probe` silently succeeds.

### Pitfall 3: `tests/test_docs_sync.py` Failing on Missing `--no-smoke-probe` or TOC Entry
**What goes wrong:** Updating `cli/publish_cmd.py` without updating `docs/CLI_REFERENCE.md` breaks `test_cli_reference_matches_live_build_parser_version_commands_and_options` (`tests/test_docs_sync.py:299-340` `[VERIFIED]`). Even worse, documenting only `` `--smoke-probe` `` while omitting `` `--no-smoke-probe` `` fails because `_collect_long_flags()` extracts EVERY string in `action.option_strings`!
**Why it happens:** `argparse.BooleanOptionalAction` adds both `"--smoke-probe"` and `"--no-smoke-probe"` to `action.option_strings`.
**How to avoid:** Add ``### `publish smoke-probe` `` (and its TOC link `` - [`publish smoke-probe`](#publish-smoke-probe) ``) plus ALL three flags (`` `--smoke-probe` ``, `` `--no-smoke-probe` ``, `` `--strict-smoke-probe` ``) to both ``### `publish steamcmd-run` `` and ``### `publish local-sync` `` in `docs/CLI_REFERENCE.md`, and run `tests/test_docs_sync.py`.
**Warning signs:** `AssertionError: docs/CLI_REFERENCE.md parser drift: publish local-sync: missing option flag '--no-smoke-probe'`.

### Pitfall 4: `__all__` Sort-Order Mismatch (`RUF022` 3-Group vs ASCII `sorted()`)
**What goes wrong:** `tests/test_publish_local_sync.py:1069` `[VERIFIED]` and `tests/test_workflow_summary.py:194` `[VERIFIED]` assert strict **RUF022 3-group sort order** (`ALL_CAPS` constants -> `CamelCase` types/classes -> `snake_case` functions) on `publish.__all__`, while `tests/test_publish_steamcmd.py:1826` `[VERIFIED]` asserts `steamcmd_module.__all__ == sorted(steamcmd_module.__all__)`.
**Why it happens:** Adding new exports to `publish/__init__.py` out of RUF022 group order fails both `ruff check` (`RUF022`) and the barrel export unit tests.
**How to avoid:** Sort `publish/smoke_probe.py.__all__` and `publish/__init__.py.__all__` in strict RUF022 3-group order and verify with `uv run --offline ruff check` + `pytest tests/test_publish_local_sync.py -k barrel`.
**Warning signs:** `RUF022 __all__ is not sorted` or `test_publish_barrel_exports_phase14_symbols_in_ruf022_order` failure.

### Pitfall 5: Steam Web API `result == 9`, String `publishedfileid`, Hostile `Retry-After`, and Legacy Receipt Compat
**What goes wrong:**
1. Steam returns `"publishedfileid": "3123456789"` as a JSON string (not `int`); strict `==` comparison against `int` fails every time!
2. Hidden/private items (`visibility: 2`, e.g., `workshop-spike.yml`) return HTTP `200` with `{"response": {"publishedfiledetails": [{"publishedfileid": "...", "result": 9}]}}` and NO `"time_updated"` key — naive `entry["time_updated"]` raises `KeyError` and wastes 45s retrying.
3. A `429` response carrying `Retry-After: 3600` stalls a CI job or Task Scheduler run for an hour if unclamped.
4. Existing v2.0 `SteamCmdPublishReceipt` JSON files lack the `"smoke_probe"` key; making it required breaks `load_publish_receipt()`.
**How to avoid:** Compare `str(raw_id) == str(publishedfileid)` (after rejecting `bool`), check `result == 9` (or missing `time_updated`) immediately on attempt `1` returning `inaccessible_or_private`, clamp numeric `Retry-After` to `remaining_budget` (`<= 45.0s`), and keep `smoke_probe: SmokeProbeResult | None = None` optional with default `None` on `SteamCmdPublishReceipt` (`schema_version: Literal[1] = 1`).
**Warning signs:** Every probe fails with `mismatched publishedfileid` or hidden-item tests loop 5 times instead of returning on attempt `1`.

### Pitfall 6: `SmokeProbeResult` Forged/Inconsistent Status vs `verified` Boolean
**What goes wrong:** Loading a tampered receipt JSON with `smoke_probe: {"status": "api_error", "verified": true, "strict": true, ...}` would slip past `SteamCmdPublishReceipt._validate_ok_invariants()` if `SmokeProbeResult` did not enforce `verified == (status == "verified")`.
**Why it happens:** Two redundant fields (`status` and `verified`) can disagree during `model_validate_json()` unless cross-validated.
**How to avoid:** Add a `@model_validator(mode="after")` on `SmokeProbeResult` asserting `self.verified == (self.status == "verified")`.
**Warning signs:** Inconsistent `SmokeProbeResult` JSON parses without raising `ValidationError`.

## Code Examples

### 1. Frozen Strict `SmokeProbeResult` DTO (D-11)
```python
# src/ets2_realism/publish/smoke_probe.py (zero internal ets2_realism imports)
SmokeProbeStatus = Literal[
    "verified",
    "stale_timestamp",
    "inaccessible_or_private",
    "baseline_unavailable",
    "api_error",
    "skipped",
]

MAX_SMOKE_PROBE_DETAIL_LEN: Final[int] = 200

class SmokeProbeResult(BaseModel):
    """Sanitized, allowlisted outcome of a read-only Steam Web API smoke probe."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    publishedfileid: int = Field(gt=0)
    status: SmokeProbeStatus
    verified: bool
    strict: bool = False
    pre_time_updated: int | None = Field(default=None, ge=0)
    post_time_updated: int | None = Field(default=None, ge=0)
    attempts: int = Field(ge=0)
    http_status: int | None = Field(default=None, ge=100, le=599)
    steam_result: int | None = None
    detail: str | None = Field(default=None, max_length=MAX_SMOKE_PROBE_DETAIL_LEN)

    @model_validator(mode="after")
    def _validate_verified_matches_status(self) -> SmokeProbeResult:
        expected_verified = self.status == "verified"
        if self.verified != expected_verified:
            raise ValueError(
                f"SmokeProbeResult.verified={self.verified!r} is inconsistent with "
                f"status={self.status!r}"
            )
        return self
```

### 2. No-Redirect Handler & Bounded `256 KiB` Stdlib HTTPS Transport (D-05)
```python
# Source: Python 3.12 stdlib urllib.request / ssl docs + D-05 requirements
STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL: Final[str] = (
    "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
)
MAX_SMOKE_PROBE_RESPONSE_BYTES: Final[int] = 256 * 1024
_READ_CHUNK_BYTES: Final[int] = 64 * 1024


class _RedirectBlockedError(ValueError):
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code} redirect rejected by smoke probe policy")


class _ResponseTooLargeError(ValueError):
    pass


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP 3xx redirects without following Location headers."""

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
        newurl: str,
    ) -> urllib.request.Request | None:
        _ = (req, fp, msg, headers, newurl)
        raise _RedirectBlockedError(code)


def _read_bounded_http_body(stream: _ReadableStream, *, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = stream.read(_READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise _ResponseTooLargeError(
                f"Steam Web API response exceeded {max_bytes} byte safety limit"
            )
        chunks.append(chunk)
    return b"".join(chunks)
```

### 3. `SteamCmdPublishReceipt._validate_ok_invariants()` Strict-Probe Guard (D-14)
```python
# src/ets2_realism/publish/steamcmd.py (extending lines 215-228 [VERIFIED])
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
    if (
        self.ok
        and self.smoke_probe is not None
        and self.smoke_probe.strict
        and not self.smoke_probe.verified
    ):
        raise ValueError(
            "SteamCmdPublishReceipt with ok=True cannot have an unverified strict smoke_probe"
        )
    return self
```

## State of the Art

| Old Approach (v2.0) | Current Approach (Phase 16 / v2.1) | When Changed | Impact |
|---------------------|-------------------------------------|--------------|--------|
| Trust SteamCMD 5-part receipt alone without live Workshop visibility confirmation | Pre-TOTP baseline capture + post-upload bounded polling of `ISteamRemoteStorage/GetPublishedFileDetails/v1/` (`post_time_updated > pre_time_updated`) | Phase 16 (v2.1) | Proves live Workshop propagation while remaining zero-dependency, warn-by-default, and TOTP-safe. |
| Manual browser refresh to verify hidden/live item update timestamp | Automated sanitized `SmokeProbeResult` telemetry in `SteamCmdPublishReceipt`, `LocalSyncSummary`, `GITHUB_STEP_SUMMARY`, PR body, and standalone `ets2-realism publish smoke-probe` | Phase 16 (v2.1) | Deterministic operator observability for both local Friday syncs and opt-in Cloud Phase B. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Real-world Valve Steam Workshop edge-cache propagation after `workshop_build_item` typically settles within `3–45s` (`[3, 6, 12, 24]s` default backoff schedule) `[ASSUMED]` | Summary / Pattern 1 | Low — warn-by-default semantics (D-13) keep `receipt.ok = True` and advance `state/published.json` without rolling back or re-uploading; operators can tune `--max-attempts` on standalone `publish smoke-probe` if needed. |

## Open Questions

None — all design, CLI default, retry budget, clock-skew fallback, receipt schema, strict-mode, summary rendering, and workflow forwarding choices are locked by `16-CONTEXT.md` (D-01 through D-17).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Offline venv execution & tool runner | ✓ | `0.11.31` `[VERIFIED: uv --version]` | — |
| `Python` | Runtime & stdlib `urllib.request`/`ssl` | ✓ | `3.12.13` `[VERIFIED: .venv]` | — |
| `pytest` | Offline unit/CLI/contract test suite | ✓ | `9.2.0` `[VERIFIED: .venv]` | — |
| `ruff` | Lint (`RUF022`, `E/F/I/UP/B/SIM`) & format check | ✓ | `0.17.5` `[VERIFIED: .venv]` | — |
| `basedpyright` | Strict static type checking (`pythonVersion = "3.12"`) | ✓ | `1.40.2` `[VERIFIED: .venv]` | — |
| `pydantic` | Frozen strict DTO models | ✓ | `2.14.3` `[VERIFIED: .venv]` | — |

**Missing dependencies with no fallback:** None.
**Missing dependencies with fallback:** None.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` (`pyproject.toml` `[tool.pytest.ini_options]`, `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`) `[VERIFIED: pyproject.toml:78-86]` |
| Config file | `pyproject.toml` `[VERIFIED: pyproject.toml]` |
| Quick run command | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_publish_local_sync.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short` |
| Static analysis gate | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| Full suite command | `uv run --offline python -u -m pytest -q --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PROBE-01 | Pure stdlib leaf (`urllib.request` + `ssl`), exact URL allowlist, `3xx` redirect blocking, `>256 KiB` truncation/rejection, `result == 9` fail-fast, `429`/`5xx`/timeout retries + bounded `Retry-After` clamping, `post > pre` & `upload_started_epoch - 120` clock-skew fallback, zero `httpx`/`fetch`/`logging`/`print()` AST purity | unit + AST purity | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py -k "smoke_probe or ast_dag_isolation" -q --tb=short` | ❌ Wave 0 (`tests/test_publish_smoke_probe.py`) / ✅ (`tests/test_cli_scaffold.py`) |
| PROBE-02 | Pre-upload capture strictly before `steamcmd +quit` and `mint_steam_totp()`, post-upload polling only after 5-part receipt `ok` (and after `finally:` secret shredding), skipped on `--dry-run`/`skipped_unchanged`/failed uploads (`status="skipped"` preserving `pre_time_updated`), optional `smoke_probe` on `SteamCmdPublishReceipt` (`schema_version: 1` backward-compatible), warn-by-default keeps `ok=True` & advances ledger, `--strict-smoke-probe` flips `ok=False` + `_validate_ok_invariants()` + blocks `finalize_published_ledger()` | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_publish_local_sync.py -k "smoke_probe or receipt or strict" -q --tb=short` | ❌ Wave 0 (`tests/test_publish_smoke_probe.py`) / ✅ (`test_publish_steamcmd.py`, `test_publish_local_sync.py`) |
| PROBE-03 | Standalone `ets2-realism publish smoke-probe` (exit `0`/`1`, `--pre-time-updated`, `--max-attempts`, `--timeout`, `--json`, `--out`), `--smoke-probe`/`--no-smoke-probe` defaults (D-01) & contradiction guard (D-02) on `local-sync` and `steamcmd-run`, sanitized telemetry in `workflow_summary.py` (`receipt-summary`, `pr-body`, `alert-issue`) and `local_sync.py` (text + JSON), `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml` with alert isolation, and `docs/CLI_REFERENCE.md` sync | unit + CLI + contract | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_workflow_summary.py tests/test_publish_local_sync.py tests/test_publish_workflow.py tests/test_docs_sync.py -q --tb=short` | ❌ Wave 0 (`tests/test_publish_smoke_probe.py`) / ✅ (all other files) |

### Sampling Rate
- **Per task commit:** `uv run --offline python -u -m pytest <changed-test-files> -q --tb=short && uv run --offline ruff check && uv run --offline basedpyright`
- **Per wave merge:** `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_publish_local_sync.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short`
- **Phase gate:** Full suite (`uv run --offline python -u -m pytest -q --tb=short`) + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` + `uv run --offline ets2-realism audit taint` all green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_publish_smoke_probe.py` — new offline test suite covering `PROBE-01` (endpoint allowlist, `_NoRedirectHandler`, `>256 KiB` body rejection, `result == 9` fail-fast, `429`/`5xx`/timeout backoff + clamped `Retry-After`, clock-skew fallback, AST purity, RUF022 `__all__`), `PROBE-02` (pre-TOTP call ordering, post-shred polling ordering, `skipped` on failed upload, warn vs strict receipt & ledger finalization), and `PROBE-03` (standalone `publish smoke-probe` CLI, `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flag matrix).
- [ ] Extend existing tests (`tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_workflow_summary.py`, `tests/test_publish_workflow.py`) for receipt invariants, local-sync dry-run/skip 0-HTTP, sanitized Markdown/text telemetry, and workflow `--smoke-probe` assertions.
- [ ] Framework install: None — `pytest 9.2.0`, `ruff 0.17.5`, and `basedpyright 1.40.2` are already installed in `.venv`.

## Security Domain

### Applicable ASVS Categories (Level 2)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (negative control) | Unauthenticated public Steam Web API endpoint; zero API keys, `Authorization`, or `Cookie` headers ever sent; SteamCMD TOTP 30s window preserved by running pre-probe strictly before `steamcmd +quit` and `mint_steam_totp()`. |
| V3 Session Management | yes (ephemeral files) | Ephemeral `0600` runscript and `config.vdf` files shredded in `finally:` immediately after SteamCMD exits, strictly BEFORE post-upload smoke-probe polling begins. |
| V4 Access Control | yes | No-redirect policy + exact URL allowlist prevents accessing internal metadata/hosts; `workshop-publish-alert` and GitHub Actions job secret isolation remain strictly unchanged. |
| V5 Input Validation | yes | Strict Pydantic v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`), positive-int `publishedfileid` validation, finite positive `timeout`, positive `max_attempts`, `SmokeProbeResult` `verified == (status == "verified")` validator, `SteamCmdPublishReceipt._validate_ok_invariants()` strict-probe check, and `_sanitize_markdown_inline()` on all rendered strings. |
| V6 Cryptography | yes (TLS) | `ssl.create_default_context()` for HTTPS certificate + hostname verification (never `ssl._create_unverified_context()`). |

### Known Threat Patterns for Python Stdlib HTTPS + SteamCMD + GitHub Actions

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SSRF / HTTP `3xx` redirect to cloud metadata (`169.254.169.254`) or arbitrary host | Tampering / Information Disclosure | Exact allowlist (`https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`) + custom `_NoRedirectHandler(HTTPRedirectHandler)` rejecting all `3xx` responses. |
| Unbounded HTTP response body OOM / DoS | Denial of Service | Up-front `Content-Length` check + `64 KiB` chunked read loop hard-capped at `256 KiB` (`MAX_SMOKE_PROBE_RESPONSE_BYTES`). |
| Hostile `Retry-After: 86400` runner stall | Denial of Service | Clamp numeric `Retry-After` to remaining backoff budget (`<= 45.0s` default); ignore non-numeric/negative values. |
| Raw HTTP HTML or secret leakage into public receipts / `GITHUB_STEP_SUMMARY` / PR bodies | Information Disclosure | Persist only allowlisted typed fields on `SmokeProbeResult`; sanitize `detail` (bounded `<= 200` chars, never raw HTTP body bytes) and pass through `_sanitize_markdown_inline()` on all Markdown surfaces. |
| Forged `ok=True` receipt with failed strict smoke probe bypassing `finalize_published_ledger()` | Tampering / Elevation of Privilege | `SmokeProbeResult._validate_verified_matches_status()` + `SteamCmdPublishReceipt._validate_ok_invariants()` reject inconsistent receipts on `model_validate_json()` and `load_publish_receipt()`. |
| Pre-upload HTTP latency expiring 30s Steam Guard TOTP code | Denial of Service | Capture `pre_time_updated` strictly before `steamcmd +quit` and `mint_steam_totp()` (D-10). |

## Sources

### Primary (HIGH confidence)
- In-repo codebase (read verbatim this session):
  - `src/ets2_realism/publish/steamcmd.py` (lines 1–928)
  - `src/ets2_realism/publish/local_sync.py` (lines 1–900)
  - `src/ets2_realism/publish/workflow_summary.py` (lines 1–661)
  - `src/ets2_realism/publish/ledger.py` (lines 1–367)
  - `src/ets2_realism/publish/changelog.py` (lines 1–120)
  - `src/ets2_realism/publish/totp.py` (lines 1–133)
  - `src/ets2_realism/publish/_io.py` (lines 1–52)
  - `src/ets2_realism/publish/__init__.py` (lines 1–217)
  - `src/ets2_realism/cli/publish_cmd.py` (lines 1–1207)
  - `src/ets2_realism/cli/_common.py` (lines 1–156)
  - `.github/workflows/phase-a-release.yml` (lines 1–825)
  - `.github/workflows/workshop-spike.yml` (lines 1–215)
  - `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`, `tests/test_docs_sync.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_workflow_summary.py`, `tests/test_publish_gate.py`
  - `docs/CLI_REFERENCE.md`, `pyproject.toml`
- Steamworks Web API Reference (`ISteamRemoteStorage/GetPublishedFileDetails/v1/` — `POST`, `application/x-www-form-urlencoded`, `itemcount=1`, `publishedfileids[0]=<id>`, JSON `response.publishedfiledetails[0]` fields `publishedfileid`, `result`, `time_updated`) `[CITED: partner.steamgames.com/doc/webapi/ISteamRemoteStorage]`
- `.planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-CONTEXT.md` (locked user decisions D-01..D-17)

### Secondary (MEDIUM confidence)
- `.planning/research/{SUMMARY,ARCHITECTURE,FEATURES,PITFALLS}.md` (v2.1 milestone research blueprints)

### Tertiary (LOW confidence)
- Live Steam Workshop CDN edge-cache propagation window (`3–45s` typical) — tracked in Assumptions Log (`A1`), mitigated by bounded 45s retry budget and warn-by-default semantics.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — Python 3.12.13 stdlib + locked Pydantic 2.14.3 verified directly in `.venv`; zero new PyPI packages.
- Architecture: HIGH — All hook points, AST DAG walls, receipt/ledger invariants, CLI parser introspection, and workflow gates verified directly against repository HEAD.
- Pitfalls: HIGH — Every pitfall (`HTTPRedirectHandler` subclassing, `BooleanOptionalAction(default=None)`, `docs/CLI_REFERENCE.md` `--no-smoke-probe` sync, RUF022 `__all__`, `result == 9`, post-shred polling) grounded in codebase inspection and empirical checks.

**Research date:** 2026-12-27
**Valid until:** 2027-01-26 (30 days — stable Python stdlib + locked internal architecture)
