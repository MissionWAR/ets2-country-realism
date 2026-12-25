---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 05
subsystem: docs-and-packaging-metadata
tags: [coach, bus, metadata, description, changelog, docs, tdd, clean-room, taint-free]
status: complete
dependency_graph:
  requires:
    - 12-01 (36 Vanilla+DLC statutory Coach speed limits & FI/EE seasonal drops)
    - 12-02 (20 European ProMods Coach audit & 6-territory motorway.urban_limit alignment)
    - 12-04 (tests/test_coach_speed_limits.py & clean-room speed_audit_allowlist.json)
    - 12-06 (quarantined maxspeed:coach probing)
  provides:
    - Updated Core, ProMods, and Combo description.txt renderers with M3 Class III Coach policy (D-13)
    - Conditional 1-line Coach policy blockquote in publish/changelog.py gated on bus speed-limit diffs (D-14)
    - Dedicated Coach (`bus`) Speed-Limit Policy section in docs/USER_GUIDE.md and linked README.md bullet (D-14)
    - Parametrized metadata, changelog boundary, and doc/taint sync regression tests (D-15)
  affects:
    - src/ets2_realism/package/metadata.py
    - src/ets2_realism/publish/changelog.py
    - docs/USER_GUIDE.md
    - README.md
    - tests/test_package_icons_metadata.py
    - tests/test_publish_release.py
    - tests/test_docs_sync.py
tech-stack:
  added: []
  patterns:
    - Shared clean-room Coach policy copy constants in package/metadata.py and publish/changelog.py
    - Strict bus_speed_changed predicate gating conditional changelog callout insertion
    - Automated check_license_taint_bytes() verification across Workshop descriptions, changelogs, and user docs
key-files:
  created: []
  modified:
    - src/ets2_realism/package/metadata.py
    - src/ets2_realism/publish/changelog.py
    - docs/USER_GUIDE.md
    - README.md
    - tests/test_package_icons_metadata.py
    - tests/test_publish_release.py
    - tests/test_docs_sync.py
key-decisions:
  - "Kept Core/Combo and ProMods Coach highlights as shared clean-room constants in package/metadata.py so all three description.txt renderers stay deterministic, taint-free, and free of volatile dates/versions (D-13)."
  - "Gated _COACH_POLICY_DIFF_NOTE strictly on prev_c.speed_limits.get('bus') != curr_c.speed_limits.get('bus') inside _render_snapshot_diff_lines(), keeping weekly fuel-only, car-only, truck-only, and identical-snapshot changelogs uncluttered (D-14)."
  - "Documented the M3 Class III Coach policy concisely in docs/USER_GUIDE.md §7 with a 5-row summary table pointing to data/laws/countries/ instead of duplicating a 56-row per-country table (D-14)."
requirements-completed:
  - COACH-04
metrics:
  duration: 10m 27s
  completed: "2026-12-14"
actuals:
  tokens: 6490
  tasks: 3
  commits: 6
  plan_head_before: c4f624e2351bd436c6c438381a11d0612d0db8f2
  plan_head_after: 2419a97a328ec41a7e33ea47f3e7879e5470f3d2
---

# Phase ETS2R-12 Plan 05: Coach Policy Packaging Metadata, Changelog Callout & Documentation Summary

Documented the verified M3 Class III belted touring-coach (`bus`) Tempo-100, EU Directive `2002/85/EC` `100 km/h` limiter, UK `>12m` `60 mph` motorway, and Finland/Estonia seasonal speed-limit policy across all three `description.txt` renderers (`Core`, `ProMods`, `Combo`), added a strictly bus-diff-gated 1-line Coach callout to weekly changelogs, authored `docs/USER_GUIDE.md` §7 plus a linked `README.md` capability bullet, and locked all contracts with clean-room TDD regression tests (`COACH-04`).

## Tasks Completed

| Task | Description | RED Commit | GREEN Commit | Files |
| --- | --- | --- | --- | --- |
| 1 | Update Core, ProMods, and Combo `description.txt` renderers with M3 Class III Coach policy & parametrized metadata/taint tests | `dd9b5fe` | `aa92120` | `tests/test_package_icons_metadata.py`, `src/ets2_realism/package/metadata.py` |
| 2 | Emit conditional 1-line Coach policy blockquote in `publish/changelog.py` iff `bus` speed limits changed | `ee826e9` | `4b86a6d` | `tests/test_publish_release.py`, `src/ets2_realism/publish/changelog.py` |
| 3 | Add `## 7. Coach (\`bus\`) Speed-Limit Policy` to `docs/USER_GUIDE.md`, linked bullet to `README.md`, and doc/taint sync tests | `e513de7` | `2419a97` | `tests/test_docs_sync.py`, `docs/USER_GUIDE.md`, `README.md` |

## TDD Gate Compliance

All three tasks executed with strict RED -> GREEN commit separation and gitignored JUnit XML RED evidence under `.gsd/tdd-evidence/12-05/`:

- **Task 1:** `test(12-05)` (`dd9b5fe`) failed 6/6 targeted parametrized tests (`task1-red.xml`: missing `'M3 Class III'` token across Core, ProMods, and Combo `summer`/`winter`) -> `feat(12-05)` (`aa92120`) passed `41 passed` (`test_package_icons_metadata.py` + `test_license_taint_gate.py`).
- **Task 2:** `test(12-05)` (`ee826e9`) failed 1/1 targeted boundary test (`task2-red.xml`: `assert 0 == 1` missing callout on Summer->Winter `FI`/`EE` diff) -> `feat(12-05)` (`4b86a6d`) passed `36 passed` (`test_publish_release.py` + `test_license_taint_gate.py`).
- **Task 3:** `test(12-05)` (`e513de7`) failed 1/1 targeted doc sync test (`task3-red.xml`: missing `## 7. Coach (\`bus\`) Speed-Limit Policy` heading) -> `docs(12-05)` (`2419a97`) passed all targeted Phase 12 offline checks (`92 passed`).

## Verification Results

- `uv run --offline ruff check`: All checks passed
- `uv run --offline ruff format --check`: 158 files already formatted
- `uv run --offline basedpyright`: 0 errors, 0 warnings, 0 notes
- `uv run --offline ets2-realism registry validate`: Registry validation passed (225 countries)
- `uv run --offline ets2-realism audit taint --json`: `ok: true`, `files_scanned: 233`, `violation_count: 0`
- `uv run --offline python -u -m pytest -q tests/test_docs_sync.py tests/test_coach_speed_limits.py tests/test_package_icons_metadata.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods"`: **92 passed in 20.36s**
- `uv run --offline python -u -m pytest -q tests/test_publish_release.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` (Task 2 GREEN): **36 passed**
- `git diff pyproject.toml uv.lock`: empty (zero dependency changes)

## Deviations from Plan

- **Verification scope adjustment (quota-directed by orchestrator):** At Task 3 final verification, ran the orchestrator-directed consolidated offline gate (`ruff check`, `ruff format --check`, `basedpyright`, `registry validate`, `audit taint --json`, and targeted suites `test_docs_sync.py`, `test_coach_speed_limits.py`, `test_package_icons_metadata.py`, `test_audit_osm_speeds.py`, `test_license_taint_gate.py`, `test_cli_scaffold.py` — 92 passed) rather than re-running the full `--cov` suite, as `test_publish_release.py` (36 passed) had just completed in Task 2 and no code paths outside the 7 declared files changed.

## Known Stubs

None.

## Self-Check: PASSED

- All 7 declared files exist and contain verified clean-room changes (`src/ets2_realism/package/metadata.py`, `src/ets2_realism/publish/changelog.py`, `docs/USER_GUIDE.md`, `README.md`, `tests/test_package_icons_metadata.py`, `tests/test_publish_release.py`, `tests/test_docs_sync.py`).
- All 6 task commits (`dd9b5fe`, `aa92120`, `ee826e9`, `4b86a6d`, `e513de7`, `2419a97`) are ancestors of `HEAD` (`2419a97`).
- `pyproject.toml`, `uv.lock`, `.planning/STATE.md`, `.planning/ROADMAP.md`, and `.planning/REQUIREMENTS.md` remain untouched.
