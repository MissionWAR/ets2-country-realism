---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 01
subsystem: publish
tags: [steamcmd, totp, hmac-sha1, vdf, workshop, pydantic, stdlib, tdd]

# Dependency graph
requires:
  - phase: 05-phase-a-publishing-ledger
    provides: Offline SCS Workshop Validator (`validate_workshop_package`) and deterministic ZIP packager (`write_deterministic_zip`)
provides:
  - Zero-dependency Python 3.12 stdlib 5-char Steam Guard HMAC-SHA1 TOTP generator and `<5s` 30s boundary guard (`src/ets2_realism/publish/totp.py`)
  - Strict 4-key Steamworks update VDF writer, `<= 8,000` UTF-8-byte plain-text changenote converter, and `--layout dir|zip` Workshop stager (`src/ets2_realism/publish/vdf.py`)
  - Offline Wave 0 + `PUB-01` unit and integration test suite (`tests/test_publish_steamcmd.py`)
affects:
  - 13-03 (SteamCMD sanitized runner consuming `totp.py` and `vdf.py`)
  - 13-05 (CLI `publish steamcmd-prep` and `publish steamcmd-run` wiring)

# Actuals (#2632, #3968)
actuals:
  tokens: 12016
  tasks: 3
  commits: 6
commits: 6
plan_head_before: 353d661c9812a62ecd4af9098676f182d8476515
plan_head_after: 9cf457a75d3ebd2379d165f7a9b911d425efb2ba

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Zero-dependency stdlib HMAC-SHA1 Steam Guard 5-char TOTP with injectable clock/sleeper and <5s window boundary wait"
    - "Strict 4-key Steamworks KeyValues update VDF serializer (appid, publishedfileid, contentfolder, changenote) with literal LF preservation and KeyValues tokenizer"
    - "Dual-layout (--layout dir|zip) Workshop staging with symlink/junction rejection and Offline SCS Validator re-verification before VDF emission"

key-files:
  created:
    - src/ets2_realism/publish/totp.py
    - src/ets2_realism/publish/vdf.py
    - tests/test_publish_steamcmd.py
  modified: []

key-decisions:
  - "Preserved unpacked versions.sii + universal/ (layout='dir') as default and added deterministic versions.sii + universal.zip (layout='zip') via write_deterministic_zip() alongside it (D-04)"
  - "Implemented a minimal KeyValues tokenizer for parse_vdf_publishedfileid() so quoted 'publishedfileid' text inside multiline changenotes cannot spoof parsed Workshop IDs (T-13-02, T-13-04)"
  - "Preserved single underscores inside identifiers (e.g., petrol_95, tier3_curated_baseline) while stripping Markdown headings, blockquotes, backticks, **, and __ bold markers in format_plain_text_changenote() (D-06)"

patterns-established:
  - "Secret-safe ValueError pattern: raise static ValueError messages `from None` in decode_shared_secret() so raw/base64 secret bytes never appear in exception messages or __cause__"
  - "Outside-contentfolder VDF guard: assert_vdf_outside_contentfolder() resolves both paths and rejects equal or descendant paths referencing SCS error 00003 before staging or writing"

requirements-completed: [PUB-01]

coverage:
  - id: D1
    description: "Zero-dependency Python 3.12 stdlib 5-char Steam Guard HMAC-SHA1 TOTP generator with <5s 30s boundary guard, injectable clock/sleeper, and secret-safe ValueError handling"
    requirement: "PUB-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_totp_known_rfc6238_steam_guard_vectors"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_totp_waits_across_30s_boundary_when_remaining_under_threshold"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_totp_does_not_wait_when_remaining_meets_or_exceeds_threshold"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_totp_rejects_empty_and_invalid_secret_without_echoing_secret_material"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_totp_rejects_negative_nan_inf_timestamp_and_invalid_threshold"
        status: pass
    human_judgment: false
  - id: D2
    description: "Strict 4-key Steamworks update VDF writer (appid 227300, publishedfileid > 0, contentfolder, changenote; omitting title/description/previewfile/visibility) strictly outside contentfolder with <= 8,000 UTF-8-byte plain-text changenote truncation"
    requirement: "PUB-01"
    verification:
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_tracer_end_to_end_dir_prep_real_changelog_and_totp"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_vdf_rejects_zero_and_negative_publishedfileid"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_vdf_rejects_vdf_inside_or_equal_to_contentfolder"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_vdf_escapes_backslashes_and_quotes_preserves_lf_and_rejects_control_chars"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_changenote_multibyte_utf8_truncation_and_empty_rejection"
        status: pass
    human_judgment: false
  - id: D3
    description: "Dual-layout (--layout dir|zip) deterministic Workshop staging with symlink/junction guards, Offline SCS Validator re-verification, concurrency isolation, AST DAG compliance, and zero new PyPI dependencies"
    requirement: "PUB-01"
    verification:
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_vdf_layout_zip_stages_two_files_validates_and_is_byte_idempotent"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_vdf_staging_rejects_symlinks_junctions_overlap_and_validator_failures"
        status: pass
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_prepare_steamcmd_upload_isolated_targets_concurrent_safe"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_publish_totp_and_vdf_have_no_print_or_logging_and_sorted_all"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 12 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 01: Steam Guard TOTP & 4-Key Steamworks VDF Primitives Summary

**Zero-dependency stdlib 5-char Steam Guard HMAC-SHA1 TOTP (`publish/totp.py`) and strict 4-key Steamworks update VDF writer, `<= 8,000`-byte plain-text changenote converter, and `--layout dir|zip` Offline-SCS-Validated Workshop stager (`publish/vdf.py`)**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-20T10:47:32Z
- **Completed:** 2026-12-20T10:59:05Z
- **Tasks:** 3
- **Files created:** 3 (`src/ets2_realism/publish/totp.py`, `src/ets2_realism/publish/vdf.py`, `tests/test_publish_steamcmd.py`)

## Accomplishments

- Implemented `src/ets2_realism/publish/totp.py` with zero new PyPI dependencies (`pyproject.toml` and `uv.lock` untouched): RFC 6238 / Steam Guard 26-char HMAC-SHA1 TOTP (`GG5F5`, `PV9M4`, `PY4YB`), injectable `clock`/`sleeper`, `<5s` 30-second boundary wait with `0.25s` safety margin, strict finite non-negative timestamp & `[0.0, 30.0)` threshold validation, and secret-safe `ValueError` handling (`from None`).
- Implemented `src/ets2_realism/publish/vdf.py` emitting strict 4-key Steamworks update VDFs (`appid "227300"`, positive `publishedfileid`, `contentfolder`, `changenote`; strictly forbidding `title`, `description`, `previewfile`, `visibility`), enforcing outside-`contentfolder` placement (`SCS 00003`), escaping `\` and `"` while preserving literal LF and rejecting non-LF control chars, truncating real 56,841-byte `CHANGELOG_SUMMER.md` and multi-byte UTF-8 text cleanly at `<= 8,000` UTF-8 bytes, and supporting byte-idempotent `--layout dir` (`versions.sii + universal/`) and `--layout zip` (`versions.sii + universal.zip`) staging with symlink/junction rejection and `validate_workshop_package()` re-verification.
- Created Wave 0 + `PUB-01` offline test suite (`tests/test_publish_steamcmd.py`, 14 tests) passing alongside `tests/test_cli_scaffold.py` (18 tests including AST DAG isolation walls), `ruff check`, `ruff format --check`, `basedpyright` (0 errors, 0 warnings across full repo), and `ets2-realism audit taint --json` (0 violations).

## TDD Gate Compliance

All 3 tasks executed under strict `TDD_MODE=true` with verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer) | `be4d805` | `RED_EVIDENCE_OK` (`1 failed`, `ModuleNotFoundError` inside `test_tracer_end_to_end_dir_prep_real_changelog_and_totp`) | `fb5d5f4` | `1 passed` tracer + `ruff` + `basedpyright`; Tracer feedback gate passed (`⚡ Tracer verified end-to-end — expanding`) |
| Task 2 (`--layout zip` & VDF guards) | `480f460` | `RED_EVIDENCE_OK` (`2 failed`, `NotImplementedError` on `layout='zip'` + `DID NOT RAISE ValueError` on empty `universal/`) | `2adcdc7` | `7 passed` + `ruff` + `basedpyright` |
| Task 3 (TOTP vectors, `<5s` wait, bounds & hygiene) | `37ed614` | `RED_EVIDENCE_OK` (`2 failed`, `slept == []` on `<5s` boundary + `struct.error` on negative timestamp) | `9cf457a` | `32 passed` (`test_publish_steamcmd.py` + `test_cli_scaffold.py`), full `ruff`, full `basedpyright`, `audit taint` (`0` hits), `git diff pyproject.toml uv.lock` clean |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `be4d805` — `test(13-01): add failing tracer test for Steam Guard TOTP and 4-key VDF dir prep`
2. **Task 1 (GREEN):** `fb5d5f4` — `feat(13-01): implement Steam Guard TOTP and strict 4-key VDF dir staging tracer`
3. **Task 2 (RED):** `480f460` — `test(13-01): add failing tests for zip layout, VDF escaping, and staging guards`
4. **Task 2 (GREEN):** `2adcdc7` — `feat(13-01): complete zip layout staging, symlink guards, and VDF validation`
5. **Task 3 (RED):** `37ed614` — `test(13-01): add TOTP vectors, boundary wait, secret-error, and hygiene tests`
6. **Task 3 (GREEN):** `9cf457a` — `feat(13-01): harden TOTP bounds and finalize PUB-01 primitives`

## Files Created/Modified

- `src/ets2_realism/publish/totp.py` — Zero-dependency stdlib 5-char Steam Guard HMAC-SHA1 TOTP generator, `SteamTotpResult`, and `<5s` 30-second window boundary wait guard.
- `src/ets2_realism/publish/vdf.py` — Strict 4-key `WorkshopUpdateVdfSpec`, `PreparedSteamCmdUpload`, KeyValues escaper & tokenizer, `<= 8,000`-byte plain-text changenote converter, outside-`contentfolder` check, and `--layout dir|zip` Workshop stager with Offline SCS Validation.
- `tests/test_publish_steamcmd.py` — 14 offline unit and integration tests covering `PUB-01` TOTP vectors, boundary wait, secret redaction, 4-key VDF, real `CHANGELOG_SUMMER.md` truncation, `--layout dir|zip` idempotency, symlink/junction guards, concurrency isolation, and AST DAG / zero-`print`/`logging` hygiene.

## Decisions Made

- Kept unpacked `versions.sii + universal/` (`layout="dir"`) as the default Workshop layout and added deterministic `versions.sii + universal.zip` (`layout="zip"` via `write_deterministic_zip()`) alongside it per D-04.
- Implemented a dedicated KeyValues tokenizer inside `parse_vdf_publishedfileid()` instead of a line-based regex so quoted `"publishedfileid"` strings embedded inside multiline `"changenote"` text cannot spoof parsed Workshop IDs.
- Preserved single underscores inside identifiers (`petrol_95`, `tier3_curated_baseline`) when stripping Markdown formatting in `format_plain_text_changenote()`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Aligned tracer TOTP clock check with `<5s` 30-second boundary semantics**
- **Found during:** Task 3 (adding `<5s` 30-second boundary wait to `mint_steam_totp()`)
- **Issue:** Task 1's plan prose specified `mint_steam_totp("MTIzNDU2Nzg5MDEyMzQ1Njc4OTA=", clock=lambda: 59.0)` asserting `waited_for_boundary is False`. However, `59 % 30 == 29`, leaving only `1.0s < 5.0s` remaining in the 30-second window, which per D-02 MUST trigger the `<5s` boundary wait (and would sleep `1.25s` on default `time.sleep`).
- **Fix:** Updated the tracer test in Task 3's RED commit (`37ed614`) to verify BOTH `min_remaining_seconds=0.0, clock=lambda: 59.0` (exact RFC 6238 `t=59` vector `"PV9M4"`, `waited_for_boundary is False`) AND default threshold at `clock=lambda: 35.0` (same `[30, 60)` window `"PV9M4"`, `25.0s >= 5.0s`, `waited_for_boundary is False`), while dedicated boundary-wait tests verify `<5s` waiting at `t=27.0`.
- **Files modified:** `tests/test_publish_steamcmd.py`
- **Verification:** `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py` (`14 passed`)
- **Committed in:** `37ed614` (Task 3 RED test commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug in plan's tracer clock example)
**Impact on plan:** Preserved exact mathematical consistency with D-02 `<5s` boundary protection and prevented real-time wall-clock sleeping in unit tests. No scope creep.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `src/ets2_realism/publish/totp.py` and `src/ets2_realism/publish/vdf.py` provide stable, strictly typed, AST-DAG-clean foundations ready for Plan 13-03 (`publish/steamcmd.py`) and Plan 13-05 (`cli/publish_cmd.py`).
- Plan 13-02 (`publish/gate.py` + selective `publish/ledger.py`) can execute cleanly without blockers.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Created files verified on disk: `src/ets2_realism/publish/totp.py`, `src/ets2_realism/publish/vdf.py`, `tests/test_publish_steamcmd.py`, `13-01-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `be4d805`, `fb5d5f4`, `480f460`, `2adcdc7`, `37ed614`, `9cf457a`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in created source files.
