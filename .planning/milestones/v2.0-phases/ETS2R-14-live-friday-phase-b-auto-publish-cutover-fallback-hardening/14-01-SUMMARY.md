---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
plan: 01
subsystem: publish
tags: [publish, gate, steamcmd, cached_login, tdd, security]

# Dependency graph
requires:
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: "Core-vs-Extended anomaly gate (publish/gate.py) and sanitized SteamCMD runner (publish/steamcmd.py)"
provides:
  - "allow_core_anomalies override partitioning and overridden_anomaly_reasons on AnomalyGateReport in publish/gate.py (D-13)"
  - "cached_login SteamAuthMode, SubprocessRunnerWithCwd, conditional working_dir cwd propagation, and expired-cache refresh hints in publish/steamcmd.py (D-05)"
affects: [14-02, 14-03, 14-04, 14-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 12054
  tasks: 2
  commits: 4
  plan_head_before: aab9145ff13357382b0544a8444814383c91fcb3
  plan_head_after: 9dcc2638b68d6369f3074fd0c85858aaa922e446

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Domain-level partitioning of overridable Core fetch/price anomalies vs unconditionally blocking Offline SCS Validator and license-taint findings"
    - "Backward-compatible SubprocessRunner | SubprocessRunnerWithCwd union with conditional cwd propagation only when working_dir is provided"
    - "Passwordless local cached_login mode preserving native SteamCMD HOME/XDG_DATA_HOME cache while zero-shredding 0600 runscripts"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/gate.py
    - src/ets2_realism/publish/steamcmd.py
    - tests/test_publish_gate.py
    - tests/test_publish_steamcmd.py

key-decisions:
  - "Partitioned evaluate_publish_anomaly_gate() findings into anomaly_findings (overridable via allow_core_anomalies=True) and validator_findings (unconditionally blocking), keeping default allow_core_anomalies=False byte-identical to Phase 13"
  - "Added SubprocessRunnerWithCwd protocol and _invoke_runner() helper so working_dir=None omits cwd and preserves 100% compatibility with Phase 13 SubprocessRunner fakes under strict basedpyright"
  - "Excluded 'Login Failure' status lines from _LOGIN_LINE_RE command-echo redaction via negative lookahead while retaining username scrubbing so expired cached_login sessions classify cleanly"

patterns-established:
  - "Core-vs-Validator Override Partition: allow_core_anomalies moves Core fetch/price anomalies to overridden_anomaly_reasons while validator_findings (00001-00010, WARN 00001/00002, ETS2R-INV-LICENSE-TAINT, missing reports, validation_ok=False) always enforce exit_code=2"
  - "Conditional CWD Runner Invocation: pass cwd=str(working_dir) strictly when working_dir is not None so legacy test doubles without cwd remain valid"

requirements-completed: [PUB-06, PUB-07]

coverage:
  - id: D1
    description: "publish/gate.py overrides Core fetch/price anomalies into overridden_anomaly_reasons when allow_core_anomalies=True while preserving Phase 13 default behavior when allow_core_anomalies=False"
    requirement: PUB-07
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_tracer_gate_allow_core_anomalies_overrides_core_fetch_and_price_anomalies"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_allow_core_anomalies_rejects_non_bool_and_preserves_default_ordering"
        status: pass
    human_judgment: false
  - id: D2
    description: "publish/gate.py never bypasses Offline SCS Workshop Validator errors/warnings (00001-00010, WARN 00001/00002), ETS2R-INV-LICENSE-TAINT, missing validation reports, or release_summary validation_ok=False even when allow_core_anomalies=True"
    requirement: PUB-07
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_allow_core_anomalies_never_bypasses_validator_or_taint_blockers"
        status: pass
    human_judgment: false
  - id: D3
    description: "publish/steamcmd.py supports passwordless cached_login mode rejecting secret fields without echoing, preserving native HOME/XDG_DATA_HOME cache, propagating working_dir as cwd, shredding 0600 runscripts, and emitting steamcmd.exe +login refresh guidance on expired cache without leaking literal usernames"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_cached_login_runscript_renders_and_rejects_secrets"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_cached_login_preserves_native_home_passes_working_dir_shreds_and_succeeds"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_cached_login_rejects_secret_fields_without_echoing_secrets"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_cached_login_expired_cache_emits_refresh_hint_without_leaking_username"
        status: pass
    human_judgment: false
  - id: D4
    description: "publish/steamcmd.py preserves backward compatibility with Phase 13 SubprocessRunner fakes without cwd when working_dir=None and keeps AST DAG isolation and uv.lock untouched"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_working_dir_none_omits_cwd_kwarg_for_legacy_runners"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_publish_steamcmd.py tests/test_cli_scaffold.py -m \"not live_network and not local_ets2 and not local_promods\" (116 passed)"
        status: pass
    human_judgment: false

# Metrics
duration: 12min
completed: 2026-12-21
status: complete
---

# Phase 14 Plan 01: Publish Gate Override & `cached_login` Foundation Summary

**Partitioned Core fetch/price anomaly overrides from non-bypassable Offline SCS Validator/taint blockers in `publish/gate.py` (`D-13`) and added password-free native-cache `cached_login` with conditional `working_dir` propagation in `publish/steamcmd.py` (`D-05`) under strict RED→GREEN TDD.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-21T16:51:33Z
- **Completed:** 2026-12-21T17:03:50Z
- **Tasks:** 2 (1 tracer + 1 auto, both strict TDD)
- **Files modified:** 4 (`src/ets2_realism/publish/gate.py`, `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`)

## Accomplishments

- Added `allow_core_anomalies: bool = False` and `overridden_anomaly_reasons: list[GateFinding]` onto `AnomalyGateReport` and partitioned `evaluate_publish_anomaly_gate()` into overridable `anomaly_findings` vs unconditionally blocking `validator_findings` (covering SCS `00001`–`00010`, `WARN 00001`/`WARN 00002`, `ETS2R-INV-LICENSE-TAINT`, missing validation reports, `validator_failed`, and `release_validation_failed`).
- Added strict boolean validation for `allow_core_anomalies` and `[OVERRIDDEN]` section rendering in `render_gate_report_text()` while keeping default `allow_core_anomalies=False` output identical to Phase 13.
- Extended `SteamAuthMode` with `"cached_login"`, enforcing zero password/TOTP/`config_vdf` inputs without echoing secrets, preserving native `HOME`/`XDG_DATA_HOME` SteamCMD cache, zero-shredding ephemeral `0600` runscripts, and propagating `cwd=str(working_dir)` strictly when `working_dir is not None` via `SubprocessRunnerWithCwd` + `_invoke_runner()`.
- Extended SteamCMD auth failure classification (`No cached credentials`, `Login Failure`, `FAILED login with result code 5`, `Two-factor code mismatch`) and appended sanitized `steamcmd.exe +login <user>` refresh guidance on `cached_login` auth failures without ever leaking the literal username.
- Verified `116 passed` across `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, and `tests/test_cli_scaffold.py`, zero `ruff check`/`ruff format`/`basedpyright` issues, and byte-identical `pyproject.toml` / `uv.lock`.

## TDD RED / GREEN / REFACTOR Evidence

- **Task 1 (Tracer — `publish/gate.py`):**
  - **RED (`79152c9`):** Added 11 failing tests in `tests/test_publish_gate.py` (`test_tracer_gate_allow_core_anomalies_overrides_core_fetch_and_price_anomalies`, 9 parametrized validator/taint non-bypassability cases, and non-bool/default-ordering tests). Ran with `--junitxml=.gsd/tdd-evidence/14-01/task1-red.xml` (`11 failed`, `exitCode=1`, `AttributeError`/`TypeError` on missing `allow_core_anomalies` contract). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`. Semantic assessment: tests executed cleanly without syntax/import/collection errors and failed strictly on the planned D-13 contract.
  - **GREEN (`9e7c313`):** Implemented `allow_core_anomalies` partitioning and `[OVERRIDDEN]` rendering in `src/ets2_realism/publish/gate.py`. Verified `56 passed` (`tests/test_publish_gate.py` + `tests/test_cli_scaffold.py`), `ruff check`, `ruff format --check`, and `basedpyright` (`0 errors, 0 warnings`). Tracer gate passed end-to-end (`⚡ Tracer verified end-to-end — expanding`).
  - **REFACTOR:** None required; implementation is minimal and clean.
- **Task 2 (`publish/steamcmd.py`):**
  - **RED (`e3a8ccd`):** Added 9 failing tests in `tests/test_publish_steamcmd.py` covering `cached_login` runscript rendering & secret rejection, native `HOME`/`XDG_DATA_HOME` preservation + `working_dir` `cwd` + shredding + 5-part proof, secret field rejection without echo, 5 parametrized expired-cache auth failure refresh-hint cases, and `working_dir=None` legacy `SubprocessRunner` compatibility. Ran with `--junitxml=.gsd/tdd-evidence/14-01/task2-red.xml` (`9 failed`, `exitCode=1`). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`. Semantic assessment: all 9 tests executed cleanly and failed strictly on the missing D-05 `cached_login` contract.
  - **GREEN (`9dcc263`):** Implemented `cached_login`, `SubprocessRunnerWithCwd`, `_invoke_runner()`, expanded auth failure patterns, and refresh guidance in `src/ets2_realism/publish/steamcmd.py`. Verified `78 passed` (`tests/test_publish_steamcmd.py` + `tests/test_cli_scaffold.py`), `ruff check`, `ruff format --check`, and `basedpyright` (`0 errors, 0 warnings`).
  - **REFACTOR:** None required.

## Task Commits

Each task was committed atomically in strict TDD order (`test` preceding `feat`):

1. **Task 1 (RED): Core anomaly override & non-bypassable Validator/taint tests** - `79152c9` (`test(14-01)`)
2. **Task 1 (GREEN): Separate overridable Core anomalies from hard validator blockers** - `9e7c313` (`feat(14-01)`)
3. **Task 2 (RED): `cached_login` mode, native cache, and conditional `working_dir` tests** - `e3a8ccd` (`test(14-01)`)
4. **Task 2 (GREEN): Add `cached_login` auth mode and conditional `working_dir` in `publish/steamcmd.py`** - `9dcc263` (`feat(14-01)`)

**Plan metadata:** recorded in final `docs(14-01)` commit.

## Files Created/Modified

- `src/ets2_realism/publish/gate.py` - Added `allow_core_anomalies` and `overridden_anomaly_reasons` fields, strict bool validation, Core-vs-Validator finding partition, and `[OVERRIDDEN]` text rendering.
- `src/ets2_realism/publish/steamcmd.py` - Added `"cached_login"` to `SteamAuthMode`, `SubprocessRunnerWithCwd` + `_invoke_runner()`, expanded expired-cache auth classification/allowlist patterns, `_LOGIN_LINE_RE` lookahead fix, and generic `steamcmd.exe +login <user>` refresh guidance.
- `tests/test_publish_gate.py` - Added 11 unit tests proving Core anomaly override vs non-bypassable Offline SCS Validator/taint blockers and default Phase 13 compatibility.
- `tests/test_publish_steamcmd.py` - Added 9 unit tests proving `cached_login` safety, native cache preservation, conditional `cwd`, shredding, expired-cache hints, and legacy runner compatibility.

## Decisions Made

- Used a `SubprocessRunner | SubprocessRunnerWithCwd` union with `_invoke_runner()` passing `cwd` strictly when `working_dir is not None`, preserving 100% compatibility with all Phase 13 `SubprocessRunner` test fakes under strict `basedpyright`.
- Kept `_CACHED_LOGIN_REFRESH_HINT` generic (`steamcmd.exe +login <user>`) and appended it after output scrubbing so the hint stays readable while never leaking the real Steam account name.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `_LOGIN_LINE_RE` redacted SteamCMD `"Login Failure"` diagnostic lines before auth classification**
- **Found during:** Task 2 (`cached_login` expired-cache test verification)
- **Issue:** `_LOGIN_LINE_RE` (`^(\s*(?:Steam>\s*)?login\b).*$`) matched lines starting with `"Login Failure for user '...'"` and replaced them with `"Login [REDACTED]"` before `classify_auth_failure()` and `extract_allowlisted_diagnostics()` ran.
- **Fix:** Added a negative lookahead `(?!\s+failure\b)` to `_LOGIN_LINE_RE` so command-echo `login <user> <pass>` lines remain fully redacted while `"Login Failure"` status lines stay classifiable (with the username still scrubbed by `case_insensitive_secrets` and `_USER_STATUS_NAME_RE`).
- **Files modified:** `src/ets2_realism/publish/steamcmd.py`
- **Verification:** All 5 parametrized cases in `test_steamcmd_cached_login_expired_cache_emits_refresh_hint_without_leaking_username` plus all existing scrubbing tests pass (`78 passed`).
- **Committed in:** `9dcc263` (Task 2 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug)
**Impact on plan:** Necessary for accurate `cached_login` failure classification without weakening secret redaction. Zero scope creep.

## Issues Encountered

- None beyond the auto-fixed `_LOGIN_LINE_RE` lookahead interaction caught by TDD.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `publish/gate.py` (`allow_core_anomalies`) and `publish/steamcmd.py` (`cached_login`, `working_dir`) are locked, typed, and verified offline — ready for Wave 2 plans (`14-02` ledger/workflow summaries & `14-03` `publish/local_sync.py` + CLI wiring).

## Self-Check: PASSED

- All 4 modified files verified present on disk (`src/ets2_realism/publish/gate.py`, `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`).
- All 4 TDD commits verified as ancestors of `HEAD` (`79152c9`, `9e7c313`, `e3a8ccd`, `9dcc263`) with `test(14-01)` preceding `feat(14-01)`.
- Combined offline verification passed (`116 passed`, `ruff check`, `ruff format --check`, `basedpyright`, `git diff --exit-code pyproject.toml uv.lock`).

---
*Phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening*
*Completed: 2026-12-21*
