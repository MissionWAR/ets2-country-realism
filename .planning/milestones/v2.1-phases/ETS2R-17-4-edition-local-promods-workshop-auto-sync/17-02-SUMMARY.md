---
phase: 17-4-edition-local-promods-workshop-auto-sync
plan: 02
status: complete
subsystem: publish
tags: [promods, snapshots, sha256sums, changenote, sii, restamp, steamcmd, smoke-probe, ast-dag, tdd]

# Dependency graph
requires:
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    plan: 01
    provides: Profile-aware prepare_steamcmd_upload(profile='promods'), LocalProModsLedger v1, ProModsBuildCallback DI protocol, and assert_promods_state_isolated()
provides:
  - ResolvedProModsSnapshots model and 3-tier fail-closed resolve_promods_snapshots() enforcing SHA256SUMS.txt + verify_snapshot_file() across explicit dir, bundle dist/snapshots/, and standalone gh release download snapshots-latest
  - Leak-free synthesize_promods_changenote() producing canonical EU/TGS/ME/MA pack labels, weekly bundle highlights, <=8,000-byte UTF-8 boundary truncation, and zero local path/filename/username leakage
  - Surgical restamp_promods_manifest_version() updating universal/manifest.sii via SiiDocument with canonical SHA-256 invariance check and profile='promods' re-validation
  - Production run_local_promods_sync() engine with single-build weekly restamping, bundle-vs-clock build_date resolution, per-run isolated temp cleanup, pre-flight & per-edition failure isolation, Phase 16 smoke-probe forwarding, and selective local ledger advancement
affects: [17-03, 17-04, 17-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 94152
  basis: touched
  tasks: 2
  commits: 4
  plan_head_before: ea93bf88dbf39b6a1f20dcf6d54ef1cb277248e0
  plan_head_after: 5f1cdd3be216dedff90be9572bf0cb72797d473e

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Strict 3-tier non-blending snapshot resolution (--snapshots-dir -> bundle dist/snapshots/ -> standalone --promods-only gh release download snapshots-latest) with fail-closed SHA256SUMS.txt and verify_snapshot_file() asserting both ok and checksum_verified"
    - "Allowlist-only logical pack mapping (EU, TGS, ME, MA) + path/.scs/username scrubbing feeding format_plain_text_changenote() for <=8,000 UTF-8 byte ProMods changenotes"
    - "Single-build ISO-week restamping via SiiDocument.parse() + write_bytes_atomic() + compute_workshop_canonical_sha256() invariance assertion + validate_workshop_package(profile='promods')"
    - "Per-run ExitStack TemporaryDirectory isolation for Tier 3 gh downloads and ephemeral ProMods builds with pre-flight and per-edition error capture into sanitized status='failed' outcomes"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/promods_sync.py
    - tests/test_publish_promods_sync.py

key-decisions:
  - "Supported both legacy ProModsSyncConfig positional invocation and explicit keyword-only parameters in run_local_promods_sync() so Wave 1 tracer tests and Wave 3 local_sync.py orchestration share one strict typed entrypoint"
  - "Wrapped Tier 3 gh downloads and ephemeral ProMods build/staging dirs inside per-run ExitStack TemporaryDirectory scopes under ephemeral_root so concurrent runs never collide and cleanup executes unconditionally in finally"
  - "Mapped packs_discovered strictly through an explicit canonical layer allowlist (EU, TGS, ME, MA) and anchored Windows drive-letter regexes with (?<![A-Za-z0-9_]) so https:// URLs stay intact while local paths, .scs names, and usernames are scrubbed"

patterns-established:
  - "Fail-closed 3-tier snapshot resolver in publish/promods_sync.py never falls through across tier boundaries and never accepts verify_snapshot_file() ok=True with checksum_verified=False"
  - "Pre-flight ledger/snapshot failures and per-edition build/upload/strict-probe failures return structured LocalSyncProModsEditionOutcome(status='failed') with scrubbed error_summary while advancing state/promods_published.local.json selectively per ok=True edition"

requirements-completed: [PMSYNC-03, PMSYNC-04]

coverage:
  - id: D1
    description: "ResolvedProModsSnapshots model and 3-tier fail-closed resolve_promods_snapshots() enforcing --snapshots-dir -> bundle dist/snapshots/ -> standalone gh release download snapshots-latest precedence, non-blending boundaries, strict all parity, symlink/junction guards, and SHA256SUMS.txt verification across all 3 tiers"
    requirement: PMSYNC-04
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_resolve_promods_snapshots_three_tier_precedence_and_fail_closed"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_resolve_promods_snapshots_strict_all_parity_and_symlink_guards"
        status: pass
    human_judgment: false
  - id: D2
    description: "Leak-free synthesize_promods_changenote() mapping logical packs into fixed deduplicated EU, TGS, ME, MA order, extracting sanitized weekly highlights from bundle CHANGELOG_{EDITION}.md (or clean header when absent), enforcing <=8,000 UTF-8 byte multi-byte truncation boundaries, and scrubbing local paths, .scs filenames, and Steam usernames"
    requirement: PMSYNC-04
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_synthesize_promods_changenote_order_highlights_utf8_bounds_and_zero_leakage"
        status: pass
    human_judgment: false
  - id: D3
    description: "Surgical restamp_promods_manifest_version() updating universal/manifest.sii via SiiDocument with control-char/quote/symlink guards, canonical SHA-256 invariance assertion, and profile='promods' re-validation"
    requirement: PMSYNC-03
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_restamp_promods_manifest_version_invariance_and_guards"
        status: pass
    human_judgment: false
  - id: D4
    description: "Production run_local_promods_sync() engine delivering single-build weekly restamping, bundle-vs-clock build_date resolution, require_all_packs=True default, per-run temp cleanup, dry-run preview, pre-flight/per-edition failure isolation, Phase 16 smoke-probe forwarding, selective local ledger advancement, and AST DAG purity"
    requirement: PMSYNC-03
    verification:
      - kind: integration
        ref: "tests/test_publish_promods_sync.py#test_run_local_promods_sync_single_build_weekly_restamp_and_build_date"
        status: pass
      - kind: integration
        ref: "tests/test_publish_promods_sync.py#test_run_local_promods_sync_failure_isolation_selective_ledger_and_smoke_probe"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_publish_promods_sync_ast_purity_and_ruf022_all"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 11min
completed: 2026-12-28
---

# Phase 17 Plan 02: 3-Tier Snapshot Resolver, Changenote Synthesis & Manifest Restamping Summary

**Complete AST-pure `publish/promods_sync.py` engine with fail-closed 3-tier `SHA256SUMS.txt` snapshot resolution, leak-free `<=8,000`-byte ProMods changenote synthesis, surgical single-build `SiiDocument` `manifest.sii` restamping, and pre-flight/per-edition failure-isolated `run_local_promods_sync()`.**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-27T23:51:41Z
- **Completed:** 2026-12-28T00:02:17Z
- **Tasks:** 2 (strict TDD RED -> GREEN per task)
- **Files modified:** 2

## Accomplishments

- Implemented `ResolvedProModsSnapshots` and 3-tier fail-closed `resolve_promods_snapshots()` (`D-10`, `D-11`, `PMSYNC-04`) resolving strictly in precedence order `--snapshots-dir` -> Phase A bundle `dist/snapshots/` -> standalone `--promods-only` `gh release download snapshots-latest`, blocking cross-tier file blending, rejecting symlinks/junctions and directory escapes, and asserting both `ok` and `checksum_verified` via `verify_snapshot_file(..., checksums_path=...)` across all 3 tiers.
- Implemented `synthesize_promods_changenote()` (`D-13`, `PMSYNC-04`) mapping canonical ProMods layer names strictly into deduplicated `EU, TGS, ME, MA` order, formatting patched country counts, sanitized fuel modules, short snapshot SHA-256, and concise weekly highlights from bundle `CHANGELOG_{EDITION}.md` (gracefully handling absent changelogs), scrubbing Windows/POSIX paths, `.scs` archive filenames, and `steam_username`, and honoring exact `<= 8,000` UTF-8 multi-byte boundaries via `format_plain_text_changenote()`.
- Implemented `restamp_promods_manifest_version()` (`D-12`, `PMSYNC-03`) rejecting control characters/quotes and symlinks/junctions, surgically updating `universal/manifest.sii` `package_version` via `SiiDocument` + `write_bytes_atomic()`, asserting `compute_workshop_canonical_sha256()` invariance, and re-validating under `profile="promods"` (`0` errors, `0` warnings).
- Upgraded `run_local_promods_sync()` (`D-06`, `D-09`, `D-12`, `PMSYNC-03`) to integrate all 3 primitives inside per-run isolated `ExitStack` temporary directories, enforce `require_all_packs=True` by default, use `release_summary_build_date` over `clock()` when a bundle is present, forward Phase 16 `smoke_probe`/`strict_smoke_probe`/`smoke_probe_transport`, capture pre-flight and per-edition failures as structured sanitized `status="failed"` outcomes, and selectively advance `state/promods_published.local.json` per confirmed `ok=True` edition while preserving `wall_specs["publish"]` (`13 passed`, `0` ruff/format/basedpyright errors).

## Task Commits

Each task followed strict TDD RED -> GREEN atomic commits:

1. **Task 1 RED (`test`):** `c1079c0` — `test(17-02): add failing tests for 3-tier snapshot resolution and changenote synthesis`
2. **Task 1 GREEN (`feat`):** `4864c77` — `feat(17-02): implement 3-tier fail-closed snapshot resolver and leak-free changenote synthesizer`
3. **Task 2 RED (`test`):** `15ed4e3` — `test(17-02): add failing tests for manifest restamping and production run_local_promods_sync`
4. **Task 2 GREEN (`feat`):** `5f1cdd3` — `feat(17-02): implement surgical manifest restamping and production run_local_promods_sync`

## Files Created/Modified

- `src/ets2_realism/publish/promods_sync.py` — Added `ResolvedProModsSnapshots`, `resolve_promods_snapshots()`, `synthesize_promods_changenote()`, `restamp_promods_manifest_version()`, path/username scrubbing helpers, and production `run_local_promods_sync()` with RUF022 3-group `__all__`.
- `tests/test_publish_promods_sync.py` — Added offline TDD suites covering 3-tier snapshot resolution, fail-closed `SHA256SUMS.txt` & symlink guards, strict `all` parity, changenote pack ordering/highlights/8,000-byte UTF-8 boundaries/zero-leakage, surgical `manifest.sii` restamping, single-build weekly versioning, `build_date` precedence, dry-run preview, pre-flight/per-edition failure isolation, Phase 16 strict smoke-probe propagation, and selective ledger advancement.

## Decisions Made

- Retained backward-compatible optional `config: ProModsSyncConfig | None = None` alongside the full explicit keyword-only signature on `run_local_promods_sync()` so both Plan `17-01`'s tracer test and Plan `17-03`'s `local_sync.py` orchestrator bind cleanly under strict `basedpyright`.
- Isolated both Tier 3 `gh release download` outputs and per-run ProMods builds/VDF staging inside nested `tempfile.TemporaryDirectory` scopes managed by `contextlib.ExitStack`, ensuring unconditional `finally:` cleanup even when callers supply an explicit `ephemeral_root`.
- Anchored the Windows drive-letter path scrubber with `(?<![A-Za-z0-9_])` so `https://` links in changelogs are never misclassified as drive letters while full Windows paths (including paths with spaces ending in `.scs`), UNC paths, POSIX home paths, `.scs` filenames, and Steam usernames are scrubbed cleanly.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Initial Task 1 GREEN draft imported `RealismSnapshot` from `ets2_realism.registry.models` instead of `ets2_realism.registry.snapshot`; caught immediately by `pytest`/`basedpyright` and corrected before Task 1 GREEN commit.
- A backgrounded Windows `pytest` run completed all 13 tests cleanly while its `pwsh` wrapper lingered; verified final `13 passed` output via `manage_task(Action="status")` and terminated the lingering wrapper cleanly.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Complete AST-pure `src/ets2_realism/publish/promods_sync.py` engine is verified offline (`13 passed`, `ruff check`, `ruff format --check`, `basedpyright` all `0`, AST isolation walls green).
- Ready for Plan `17-03` to wire `run_local_promods_sync()` into `src/ets2_realism/publish/local_sync.py` for 4-edition sequential orchestration and expose all Phase 17 symbols in `src/ets2_realism/publish/__init__.py`.

## Self-Check: PASSED
