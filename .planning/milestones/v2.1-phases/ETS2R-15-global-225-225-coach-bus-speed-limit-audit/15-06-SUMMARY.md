---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 06
subsystem: docs
tags: [coach, bus, speed-limits, metadata, promods, combo, docs, clean-room, tdd]

requires:
  - phase: 15-global-225-225-coach-bus-speed-limit-audit
    provides: "All 225/225 audited country JSONs, synced clean-room speed_audit_allowlist.json, 3-dict regression pins, and 225-file license-taint gate (Plans 15-01 through 15-05)"
provides:
  - "Updated _PROMODS_COACH_POLICY_HIGHLIGHT and new _COMBO_COACH_POLICY_HIGHLIGHT in src/ets2_realism/package/metadata.py covering ProMods (EU + ME + MA + TGS) and 225/225 global Combo Coach policies while leaving Core render_description_txt() byte-identical (D-11)"
  - "Expanded docs/USER_GUIDE.md §7 covering all 225/225 territories (55 EU + 170 non-EU) with a compact 6-region non-EU speed-limiter summary table (15 Markdown table lines <= 20), zero-invented-winter-drop & transparent D-03 heavy-vehicle fallback notes, and 20-country ProMods non-EU motorway.urban_limit parity + GL/PS preservation (D-12)"
  - "Updated single README.md Coach (bus) capability bullet reflecting 225/225 global coverage while preserving all Phase 12 tokens and zero license taint (D-12)"
  - "Synchronized metadata and documentation regression tests in tests/test_package_icons_metadata.py and tests/test_docs_sync.py"
affects:
  - phase-15-verification
  - phase-17-local-promods-sync

actuals:
  tokens: 36700
  basis: touched
  tasks: 2
  commits: 4
  plan_head_before: 17d3a67e2c12b14dac4b309fedba352b3192a175
  plan_head_after: 8dd461dcdc8ca949e34945822f3adee06027cb64

tech-stack:
  added: []
  patterns:
    - "Edition-scoped Workshop description.txt highlights (_COACH_POLICY_HIGHLIGHT frozen for Core, _PROMODS_COACH_POLICY_HIGHLIGHT for ProMods EU+ME+MA+TGS, _COMBO_COACH_POLICY_HIGHLIGHT for 225/225 Combo)"
    - "Compact 6-region non-EU summary table in USER_GUIDE.md §7 guarded by <= 20 table-row cap and check_license_taint_bytes() in tests/test_docs_sync.py"

key-files:
  created: []
  modified:
    - src/ets2_realism/package/metadata.py
    - docs/USER_GUIDE.md
    - README.md
    - tests/test_package_icons_metadata.py
    - tests/test_docs_sync.py

key-decisions:
  - "Kept _COACH_POLICY_HIGHLIGHT and render_description_txt() (Core) byte-identical to pre-Phase-15 HEAD so Vanilla+DLC Core Workshop SHA-256 hashes incur zero payload churn (D-11), while updating _PROMODS_COACH_POLICY_HIGHLIGHT and introducing _COMBO_COACH_POLICY_HIGHLIGHT"
  - "Expanded docs/USER_GUIDE.md §7 with a 6-region non-EU speed-limiter summary table (15 total table lines, guarded cleanly at <= 20 in tests/test_docs_sync.py) and transparent D-03 heavy-vehicle fallback disclosure rather than duplicating a 225-row lookup table (D-12)"

patterns-established:
  - "Core description.txt non-mutation regression assertion ('225/225' and 'ADR 65/00' excluded from Core) alongside ProMods and Combo global Coach policy checks"

requirements-completed:
  - COACH-08

coverage:
  - id: D1
    description: "Updated _PROMODS_COACH_POLICY_HIGHLIGHT (EU + ME + MA + TGS non-EU limits, zero invented winter drops, 3-class motorway.urban_limit alignment) and added _COMBO_COACH_POLICY_HIGHLIGHT (225/225 global territories, regional non-EU speed limiters AU ADR 65/00, SG 60, HK 70, EAC 80, MY 90, US 70 mph, KZ/IR/PK 110 km/h) in src/ets2_realism/package/metadata.py while leaving Core render_description_txt() byte-identical (D-11)"
    requirement: COACH-08
    verification:
      - kind: unit
        ref: "tests/test_package_icons_metadata.py#test_render_description_txt_hygiene_attribution_and_no_volatile_tokens"
        status: pass
      - kind: unit
        ref: "tests/test_package_icons_metadata.py#test_manifest_embeds_self_exclusion_comment_and_promods_metadata"
        status: pass
      - kind: unit
        ref: "tests/test_package_icons_metadata.py#test_render_combo_description_txt_hygiene_attribution_coach_policy_and_no_taint"
        status: pass
      - kind: integration
        ref: "tests/test_package_builder.py + tests/test_promods_builder.py + tests/test_compose_local.py (51 passed, 2 local-env skipped)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Expanded docs/USER_GUIDE.md §7 with 225/225 coverage (55 EU + 170 non-EU), compact 6-region non-EU speed-limiter summary table (15 rows <= 20), zero-invented-winter-drop & transparent D-03 heavy-vehicle fallback notes, and 20-country ProMods non-EU motorway.urban_limit parity plus GL/PS preservation, and updated README.md single Coach (bus) bullet to 225/225 with zero license taint (D-12)"
    requirement: COACH-08
    verification:
      - kind: unit
        ref: "tests/test_docs_sync.py#test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free"
        status: pass
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json (files_scanned: 233, ok: true, violation_count: 0)"
        status: pass
    human_judgment: true
    rationale: "Plan 15-06 Flagged Assumptions surfaced COACH-08 prose clarity, regional table conciseness, and honest representation of D-03 heavy-vehicle fallback territories for human/verifier review alongside mechanical token, row-cap, Core-non-mutation, and taint checks."

duration: 44min
completed: 2026-12-26
status: complete
---

# Phase 15 Plan 06: Global Coach Policy Docs & ProMods/Combo Metadata Sync Summary

**Updated ProMods (`EU + ME + MA + TGS`) and Combo (`225/225`) `description.txt` highlights in `src/ets2_realism/package/metadata.py` with Core byte-untouched (D-11), expanded `docs/USER_GUIDE.md` §7 with a compact 6-region non-EU speed-limiter summary table and updated the single `README.md` Coach bullet to `225/225` (D-12), and synced metadata/doc regression tests with `0` taint violations**

## Performance

- **Duration:** 44 min (wall time; includes ~36 min idle wait during a Windows `pwsh` missed-exit-wakeup on `task-41`; active execution ~8 min)
- **Started:** 2026-12-26T22:50:05Z
- **Completed:** 2026-12-26T23:34:26Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Updated `_PROMODS_COACH_POLICY_HIGHLIGHT` and introduced `_COMBO_COACH_POLICY_HIGHLIGHT` in `src/ets2_realism/package/metadata.py` (wired into `render_promods_description_txt()` and `render_combo_description_txt()`), leaving `_COACH_POLICY_HIGHLIGHT` and `render_description_txt()` (`Core`) completely byte-identical to pre-Phase-15 HEAD for zero Core Workshop SHA-256 churn (`D-11`, `T-15-11`).
- Expanded `docs/USER_GUIDE.md` §7 (`## 7. Coach (\`bus\`) Speed-Limit Policy`) to cover all **`225/225`** territories (`55` European + `170` non-European) with the preserved EU Core Statutory Rules table plus a compact **6-region non-EU speed-limiter summary table** (`15` total Markdown table lines `<= 20`), documenting regional speed limiters (`AU ADR 65/00`, `SG 60`, `HK 70`, `EAC 80`, `MY 90`, `US 70 mph`, `KZ/IR/PK 110 km/h`), zero invented non-EU calendar winter drops, transparent D-03 heavy-vehicle fallback disclosure, and 20-country ProMods non-EU `motorway.urban_limit` parity plus `GL`/`PS` no-motorway `50` preservation (`D-12`).
- Updated the single `Coach (\`bus\`)` capability bullet under `### Key Technical Capabilities` in `README.md` to **`225/225`** global coverage while retaining every Phase 12 required token and link to `docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy`.
- Extended `tests/test_package_icons_metadata.py` (Core non-mutation checks + ProMods/Combo global Coach tokens) and `tests/test_docs_sync.py` (table-row cap cleanly raised to `<= 20`, global `225`/`170`/`ADR 65/00`/`non-EU`/`zero invented`/`GL`/`PS`/`no-motorway` tokens, and `check_license_taint_bytes()`), verified across `pytest`, `ruff check`, `ruff format --check`, `basedpyright` (`0` errors), and `ets2-realism audit taint --json` (`files_scanned: 233`, `ok: true`, `violation_count: 0`).

## Task Commits

Each task was committed atomically following strict TDD RED -> GREEN ordering:

1. **Task 1 (RED): Add failing tests for ProMods and Combo Coach metadata** - `e91b5de` (`test`)
   - Verified RED (`RED_EVIDENCE_OK` via JUnit XML classifier): all 4 targeted parameterized tests (`test_manifest_embeds_self_exclusion_comment_and_promods_metadata[summer|winter]` failing on `AssertionError: assert 'non-EU' in ...` and `test_render_combo_description_txt_hygiene_attribution_coach_policy_and_no_taint[summer|winter]` failing on `AssertionError: assert '225/225' in ...`) failed cleanly on planned assertions with zero collection, import, syntax, or fixture faults (`17 passed, 4 failed`).
2. **Task 1 (GREEN): Update ProMods and Combo Coach policy metadata** - `58f8191` (`feat`)
3. **Task 2 (RED): Add failing docs sync tests for 225/225 Coach policy** - `a83853d` (`test`)
   - Verified RED (`RED_EVIDENCE_OK` via JUnit XML classifier): `test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free` failed cleanly on `AssertionError: Missing Coach policy token '225' in USER_GUIDE.md §7` with zero collection, import, syntax, or fixture faults (`18 passed, 1 failed`).
4. **Task 2 (GREEN): Expand USER_GUIDE section 7 and README Coach policy to 225/225** - `8dd461d` (`docs`)

## Files Created/Modified
- `src/ets2_realism/package/metadata.py` - Updated `_PROMODS_COACH_POLICY_HIGHLIGHT` and added `_COMBO_COACH_POLICY_HIGHLIGHT` for `render_promods_description_txt()` and `render_combo_description_txt()`; Core `_COACH_POLICY_HIGHLIGHT` and `render_description_txt()` untouched.
- `docs/USER_GUIDE.md` - Expanded §7 to `225/225` territories with 6-region non-EU speed-limiter summary table (`15` rows `<= 20`), zero-invented-winter-drop & transparent D-03 heavy-vehicle fallback notes, and 20-country ProMods non-EU `motorway.urban_limit` parity + `GL`/`PS` preservation.
- `README.md` - Updated single `Coach (\`bus\`)` capability bullet to `225/225` global coverage (`55` EU + `170` non-EU) preserving all Phase 12 tokens.
- `tests/test_package_icons_metadata.py` - Added Core non-mutation (`"225/225" not in text`, `"ADR 65/00" not in text`) and ProMods/Combo global Coach token assertions.
- `tests/test_docs_sync.py` - Raised §7 table-row cap to `<= 20` and added global `225`/`170`/`ADR 65/00`/`ProMods`/`non-EU`/`zero invented`/`GL`/`PS`/`no-motorway` and `README.md` `225/225` token assertions.

## Decisions Made
- Kept `_COACH_POLICY_HIGHLIGHT` and `render_description_txt()` (`Core`) byte-identical to pre-Phase-15 HEAD so Vanilla+DLC Core Workshop SHA-256 hashes incur zero payload churn (`D-11`).
- Documented small-island and developing-nation fallback territories transparently as heavy-vehicle (`truck`) or uniform general island fallbacks in `docs/USER_GUIDE.md` §7 rather than implying separate digitized coach statutes (`COACH-08` transparency prohibition).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- On Windows `pwsh`, backgrounded `pytest` verification tasks (`task-41`, `task-72`) completed cleanly in their logs (`51 passed, 2 skipped` and `61 passed`) and hit the known Windows missed-exit-wakeup quirk; inspecting task logs confirmed zero errors and cancelling the stale handle allowed execution to continue cleanly.

## Known Stubs
None — all documentation sections, Workshop metadata renderers, and regression assertions are complete and wired.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All 6 plans of Phase 15 (`15-01` through `15-06`, covering `COACH-05`, `COACH-06`, `COACH-07`, `COACH-08`) are complete.
- Ready for Phase 15 verification (`/gsd-verify-work` / phase verifier) and code review before advancing to Phase 16 (`PUB-V2X-01`).

## Self-Check: PASSED
- Verified all 5 modified files exist on disk (`src/ets2_realism/package/metadata.py`, `docs/USER_GUIDE.md`, `README.md`, `tests/test_package_icons_metadata.py`, `tests/test_docs_sync.py`).
- Verified all 4 commits (`e91b5de`, `58f8191`, `a83853d`, `8dd461d`) are ancestors of `HEAD` (`plan_head_before: 17d3a67e2c12b14dac4b309fedba352b3192a175`, `commits: 4`).
- Verified `gsd-tools uat classify-coverage` on `15-06-SUMMARY.md` passes with zero errors (`missing_block: false`, `errors: []`).
- Verified `67/67` tests in `test_coach_speed_limits.py`, `test_docs_sync.py`, `test_package_icons_metadata.py`, and `test_license_taint_gate.py`; `51 passed, 2 skipped` in `test_package_icons_metadata.py`, `test_package_builder.py`, `test_promods_builder.py`, and `test_compose_local.py`; repo-wide `ruff check` & `ruff format --check` (`168` files); `basedpyright` (`0` errors); and `ets2-realism audit taint --json` (`files_scanned: 233`, `ok: true`, `violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
