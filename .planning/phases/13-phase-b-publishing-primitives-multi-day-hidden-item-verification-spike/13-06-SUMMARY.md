---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 06
subsystem: infra
tags: [github-actions, steamcmd, workshop-sandbox, security-isolation, runbook, docs, contract-tests, tdd]

# Dependency graph
requires:
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: "All 6 `ets2-realism publish` CLI subcommands (`release`, `format-summary --mode receipt-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), 82-export `publish/__init__.py` barrel, and Wave 4 synchronized `docs/CLI_REFERENCE.md` (Plans 13-01..13-05)"
provides:
  - "Dormant-by-default 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA-pinned Actions, Valve native `steamcmd_linux.tar.gz`, receipt-only artifact upload)"
  - "Local-first + optional cloud spike runbook `docs/WORKSHOP_PUBLISHING.md` covering zero-secret Friday uploads (`421800` GUI + local `steamcmd`), optional `workshop-sandbox` spike setup, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup + `421800` re-adoption checklist, and Phase 14 cutover gate criteria"
  - "Resolved `[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)` cross-reference link in `docs/CLI_REFERENCE.md`"
  - "Extended `tests/test_publish_workflow.py` (771 lines) enforcing universal read-only guards, `_extract_job_block()` job-level secret isolation, native SteamCMD, dormant cron, and clean-room zero-taint hygiene"
affects:
  - 14 (Phase B live Friday Workshop auto-publish cutover remains hard-gated on empirical multi-day spike PASS or explicit local-only decision per D-12)

# Actuals (#2632, #3968)
actuals:
  tokens: 10433
  tasks: 3
  commits: 5
commits: 5
plan_head_before: d1ebb4a8241b96dd8105992ff2560f1bcf30d81d
plan_head_after: a309d69daf37aed00beefb3ab45a5e13ef7a9ccb

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "2-job secret-isolated GitHub Actions publishing pattern: untrusted `build-and-validate` (zero secrets, `persist-credentials: false`) -> `publish-sandbox` (`needs: build-and-validate`, `environment: workshop-sandbox`, re-validates artifact before Valve native `steamcmd_linux.tar.gz`, uploads sanitized receipt JSON only)"
    - "Dormant-by-default scheduled spike pattern: active `workflow_dispatch` with choice inputs (`edition`, `layout`, `auth_mode`) + commented-out `# schedule:` / `#   - cron: \"0 9 * * *\"` preventing failed scheduled emails while `workshop-sandbox` secrets are unconfigured"
    - "Job-scoped workflow security testing (`_extract_job_block()`) verifying secret isolation inside `build-and-validate`, strict step ordering inside `publish-sandbox`, and zero Docker/third-party SteamCMD Action references"

key-files:
  created:
    - .github/workflows/workshop-spike.yml
    - docs/WORKSHOP_PUBLISHING.md
  modified:
    - docs/CLI_REFERENCE.md
    - tests/test_publish_workflow.py

key-decisions:
  - "Kept `.github/workflows/workshop-spike.yml` strictly dormant (`workflow_dispatch` active, daily `schedule:` cron commented out, `contents: read`, `persist-credentials: false`, zero Git writes) so zero failed scheduled runs fire while `workshop-sandbox` is unconfigured (D-10, T-13-24, T-13-28)"
  - "Matched Docker `steamcmd/steamcmd` image references in `tests/test_publish_workflow.py` with a boundary-aware regex plus `container:`/`docker://` checks so native `$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz` and `$RUNNER_TEMP/steamcmd/steamcmd.sh` paths pass cleanly while Docker images remain blocked (T-13-26)"
  - "Structured `docs/WORKSHOP_PUBLISHING.md` local-first (zero-secret Friday `421800` GUI and local SteamCMD upload before optional `workshop-sandbox` cloud spike) with explicit live-account (`76561198446171414`) protection and mandatory `mod_items_data.sii` backup before clearing (D-01, D-11, D-12, T-13-28)"

patterns-established:
  - "All 4 repository GitHub Actions workflows (`ci.yml`, `phase-a-release.yml`, `osm-speed-audit.yml`, `workshop-spike.yml`) are universally audited for 40-char SHA Action pinning, zero `${{` inside `run:`, zero inline Python, and read-only checkout `persist-credentials: false`"
  - "Every new publishing workflow and operator runbook is verified with `check_license_taint_bytes()` in automated contract tests alongside repository-wide `ets2-realism audit taint --json`"

requirements-completed: [PUB-05]

coverage:
  - id: D1
    description: "Dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA-pinned Actions including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`, Valve native `steamcmd_linux.tar.gz`, zero `${{` in `run:`, zero inline Python, `contents: read`, `persist-credentials: false`, zero Git writes, receipt-only upload)"
    requirement: "PUB-05"
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_workshop_spike_workflow_exists_dormant_triggers_read_only_and_zero_git_writes"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_workshop_spike_workflow_two_job_secret_isolation_and_native_steamcmd"
        status: pass
    human_judgment: false
  - id: D2
    description: "Local-first + optional cloud spike runbook `docs/WORKSHOP_PUBLISHING.md` (zero-secret Friday `421800` + local SteamCMD upload, optional `workshop-sandbox` setup, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup + `421800` re-adoption checklist, account `76561198446171414` safety warning, Phase 14 cutover gate) linked from `docs/CLI_REFERENCE.md`"
    requirement: "PUB-05"
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_workshop_publishing_runbook_exists_hygiene_sections_and_zero_taint"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_user_docs_relative_markdown_links_and_anchors_resolve_on_disk"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
    human_judgment: false
  - id: D3
    description: "Complete Phase 13 offline quality, coverage, taint, and dependency-freeze gate (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest --cov=ets2_realism --cov-fail-under=85` -> 958 passed & 91.45% coverage, `audit taint --json` -> 0 violations, `pyproject.toml`/`uv.lock`/`.github/workflows/phase-a-release.yml` untouched)"
    requirement: "PUB-05"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q -m 'not live_network and not local_ets2 and not local_promods' --cov=ets2_realism --cov-fail-under=85"
        status: pass
      - kind: other
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json && git diff --exit-code pyproject.toml uv.lock .github/workflows/phase-a-release.yml"
        status: pass
    human_judgment: false
  - id: D4
    description: "Maintainer-gated multi-day (`>= 2-3` consecutive days) empirical hidden-item (`visibility: 2`) spike on `ubuntu-latest` proving durable headless auth (zero token rot), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after backing up and clearing `mod_items_data.sii` (backstop per D-12)"
    requirement: "PUB-05"
    verification: []
    human_judgment: true
    rationale: "External live Steam Workshop upload on ubuntu-latest (`workshop-sandbox`), live ETS2 1.62+ runtime game.log.txt mounting, and Steam Tool 421800 GUI re-adoption are maintainer-gated and optional until workshop-sandbox secrets are provisioned (D-12); Phase 14 live cutover remains hard-gated on empirical spike PASS or an explicit maintainer decision to stay local-only."

# Metrics
duration: 19 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 06: Hidden-Item Verification Spike Workflow, Runbook & Phase 13 Offline Gate Summary

**Authored dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`workshop-sandbox`, Valve native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, receipt-only upload), local-first + spike runbook `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md` cross-link, and 771-line workflow/runbook security contract suite passing the full Phase 13 offline gate (`958 passed`, `91.45%` coverage, `0` taint/lint/type errors)**

## Performance

- **Duration:** 19 min
- **Started:** 2026-12-20T13:00:22Z
- **Completed:** 2026-12-20T13:19:52Z
- **Tasks:** 3
- **Files modified:** 4 (`.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, `tests/test_publish_workflow.py`)

## Accomplishments

- Authored `.github/workflows/workshop-spike.yml` (UTF-8 no-BOM LF) enforcing a strict 2-job secret boundary: `build-and-validate` runs with zero Steam secrets, zero `environment:`, zero `steamcmd`, and `persist-credentials: false`, uploading `workshop-spike-payload`; `publish-sandbox` (`needs: build-and-validate`, `environment: workshop-sandbox`) downloads the payload via `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`, re-validates (`validate workshop` + `audit taint`), installs `lib32gcc-s1` + Valve native `steamcmd_linux.tar.gz`, executes `publish steamcmd-prep` and `publish steamcmd-run`, appends a sanitized receipt summary (`publish format-summary --mode receipt-summary`, `if: always()`), and uploads ONLY `dist/receipts/workshop-spike-receipt.json` (`if: always()`). Daily cron (`# schedule:` / `#   - cron: "0 9 * * *"`) stays commented out by default alongside active `workflow_dispatch` (`edition`, `layout`, `auth_mode`) with `contents: read` and zero Git writes (`D-01`, `D-10`, `T-13-24`..`T-13-28`).
- Authored `docs/WORKSHOP_PUBLISHING.md` (UTF-8 no-BOM LF, zero stale tokens, zero license taint) leading with zero-secret local Friday uploads (`phase-a-release-bundle` + `publish gate` + `SCS Workshop Uploader` `421800` GUI or local `steamcmd-prep` / `steamcmd-run` / `finalize-ledger`), followed by optional `workshop-sandbox` hidden-item (`visibility: 2`) spike setup, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup before clearing + `421800` re-adoption checklist, live-account (`76561198446171414`) protection warning, and Phase 14 live cutover gate criteria (`D-01`, `D-11`, `D-12`, `T-13-28`).
- Linked `[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)` inside the `publish` section of `docs/CLI_REFERENCE.md`, preserving 100% live `build_parser()` sync and relative link/anchor resolution in `tests/test_docs_sync.py`.
- Extended `tests/test_publish_workflow.py` to 771 lines with universal 4-workflow read-only guard coverage, `_extract_job_block()` job-level secret-isolation and step-ordering verification, dormant-cron & native-SteamCMD checks, and `check_license_taint_bytes()` verification on both `.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md`.
- Passed the complete Phase 13 offline verification gate: `ruff check` (`All checks passed!`), `ruff format --check` (`165 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), full offline `pytest --cov=ets2_realism --cov-fail-under=85` (`958 passed, 35 deselected` in `9m50s`, `91.45%` `sysmon` line coverage), `ets2-realism audit taint --json` (`233 files scanned, 0 violations`), and `git diff --exit-code pyproject.toml uv.lock .github/workflows/phase-a-release.yml` (exit `0`, also zero diff vs `master`).

## TDD Gate Compliance

All plan deliverables executed under strict `TDD_MODE=true` with machine-verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer: `.github/workflows/workshop-spike.yml`) | `3d9c297` (+ test regex refinement `d5f3895`) | `RED_EVIDENCE_OK` (`3 failed, 11 passed`: `AssertionError: .github/workflows/workshop-spike.yml must exist` + missing `'workshop-spike.yml'` in universal workflow guard) | `76ae7e7` | `14 passed` (`tests/test_publish_workflow.py`) + `ruff` + `basedpyright`; Tracer feedback gate passed (`⚡ Tracer verified end-to-end — expanding`, `1 passed` in `0.02s`) |
| Task 2 (`docs/WORKSHOP_PUBLISHING.md` + `docs/CLI_REFERENCE.md` link) | `0bddcaa` | `RED_EVIDENCE_OK` (`1 failed, 14 passed`: `AssertionError: docs/WORKSHOP_PUBLISHING.md must exist`) | `a309d69` | `49 passed` (`test_publish_workflow.py`, `test_docs_sync.py`, `test_cli_scaffold.py`) in `1.70s` |
| Task 3 (Full Phase 13 offline verification gate) | Covered by `3d9c297`, `d5f3895`, `0bddcaa` | All contract assertions added RED-first and passing GREEN | Verified on `a309d69` | `ruff check` clean, `ruff format --check` (`165 files`), `basedpyright` (`0 errors, 0 warnings`), full offline `pytest --cov-fail-under=85` (`958 passed`, `91.45%`), `ets2-realism audit taint --json` (`0` violations), `pyproject.toml` / `uv.lock` / `phase-a-release.yml` untouched |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `3d9c297` — `test(13-06): add failing contract tests for dormant 2-job workshop-spike.yml`
2. **Task 1 (RED test refinement):** `d5f3895` — `test(13-06): tighten Docker image regex to allow native steamcmd/steamcmd.sh path`
3. **Task 1 (GREEN):** `76ae7e7` — `feat(13-06): add dormant 2-job secret-isolated workshop-spike.yml workflow`
4. **Task 2 (RED):** `0bddcaa` — `test(13-06): add failing hygiene, backup, cross-link, and taint tests for WORKSHOP_PUBLISHING.md`
5. **Task 2 (GREEN):** `a309d69` — `feat(13-06): author local-first and workshop-sandbox publishing runbook and link from CLI reference`

## Files Created/Modified

- `.github/workflows/workshop-spike.yml` — Dormant-by-default 2-job secret-isolated hidden-item verification workflow (`build-and-validate` -> `publish-sandbox` using `environment: workshop-sandbox`, 40-char SHA-pinned Actions, Valve native `steamcmd_linux.tar.gz`, receipt-only artifact upload).
- `docs/WORKSHOP_PUBLISHING.md` — Local-first Friday upload runbook (`421800` GUI + local SteamCMD), optional `workshop-sandbox` hidden-item spike guide, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup + `421800` re-adoption checklist, and Phase 14 cutover gate criteria.
- `docs/CLI_REFERENCE.md` — Added `[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)` cross-reference link in the `publish` section.
- `tests/test_publish_workflow.py` — Extended to 771 lines with universal 4-workflow read-only guard inclusion, `_extract_job_block()`, dormant-trigger/zero-Git-write assertions, 2-job secret-isolation & native-SteamCMD ordering checks, and `docs/WORKSHOP_PUBLISHING.md` hygiene/backup/cross-link/taint tests.

## Decisions Made

- Kept `.github/workflows/workshop-spike.yml` dormant by default (`workflow_dispatch` active, daily `schedule:` cron commented out, `contents: read`, `persist-credentials: false`, zero Git writes) so zero failed scheduled runs or alert emails occur until `workshop-sandbox` secrets are provisioned (`D-10`, `T-13-24`, `T-13-28`).
- Refined the Docker `steamcmd/steamcmd` check in `tests/test_publish_workflow.py` to match container image references (`container:`, `docker://`, boundary-anchored `steamcmd/steamcmd`) without false-matching Valve's native `$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz` and `$RUNNER_TEMP/steamcmd/steamcmd.sh` paths (`T-13-26`).
- Structured `docs/WORKSHOP_PUBLISHING.md` local-first so maintainers can complete zero-secret Friday uploads immediately via `421800` GUI or local `steamcmd`, while documenting mandatory `mod_items_data.sii` backup before clearing and full live-account (`76561198446171414`) protection (`D-01`, `D-11`, `D-12`, `T-13-28`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- In Task 1 GREEN, a literal `steamcmd/steamcmd` substring check in the new test initially matched `$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz` and a comment mentioning `ets2-realism publish steamcmd-run` inside the SteamCMD installation step affected substring order checks; tightened the Docker image regex (`d5f3895`) and reworded the comment (`76ae7e7`), after which all 14 workflow tests passed immediately.
- In Task 2 GREEN, Row C of the top overview comparison table in `docs/WORKSHOP_PUBLISHING.md` initially contained the phrase `Optional Cloud Hidden-Item Spike` ahead of the `## 1. Easy Local Friday Upload` heading; shortened the table cell to `Optional Cloud workshop-sandbox Spike` before committing `a309d69`, passing all 49 tests across `test_publish_workflow.py`, `test_docs_sync.py`, and `test_cli_scaffold.py`.

## User Setup Required

None for local Friday publishing or Phase 13 offline verification (`D-01`, `D-12`).

**Optional maintainer-gated cloud spike (`workshop-sandbox`):** When/if the maintainer elects to execute the multi-day hidden-item verification spike prior to Phase 14 cutover, follow [docs/WORKSHOP_PUBLISHING.md](../../../docs/WORKSHOP_PUBLISHING.md) Section 2–4 to create a separate hidden (`visibility: 2`) test Workshop item, configure GitHub Environment `workshop-sandbox` (`STEAM_SANDBOX_ITEM_ID`, `STEAM_USERNAME`, plus `STEAM_PASSWORD` + `STEAM_SHARED_SECRET` for `totp` or `STEAM_CONFIG_VDF` for `config_vdf`), run `.github/workflows/workshop-spike.yml` over `>= 2–3` consecutive days, and verify ETS2 `1.62+` `game.log.txt` + `421800` re-adoption after backing up `mod_items_data.sii`.

## Next Phase Readiness

- All 6 Phase 13 plans (`13-01` through `13-06`) are complete and pass 100% of offline verification gates (`958 passed`, `91.45%` coverage, `0` `ruff`/`basedpyright`/`audit taint` errors, zero changes to `pyproject.toml`, `uv.lock`, or `.github/workflows/phase-a-release.yml`).
- Phase 14 (`PUB-06`/`PUB-07` live Friday cutover in `.github/workflows/phase-a-release.yml`) remains explicitly hard-gated per `D-12` on either empirical multi-day hidden-item spike PASS (`workshop-sandbox` + ETS2 `1.62+` `game.log.txt` + `421800` re-adoption) or an explicit maintainer decision to stay on the zero-secret local Friday workflow.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Created/modified files verified on disk: `.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, `tests/test_publish_workflow.py`, `13-06-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `3d9c297`, `d5f3895`, `76ae7e7`, `0bddcaa`, `a309d69`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in created/modified files.
- Complete Phase 13 offline verification gate verified: `ruff check` (`0`), `ruff format --check` (`165 files`), `basedpyright` (`0 errors, 0 warnings`), full offline `pytest --cov-fail-under=85` (`958 passed`, `91.45%`), `audit taint --json` (`0` violations), and `pyproject.toml`/`uv.lock`/`.github/workflows/phase-a-release.yml` untouched.
