---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
completed: 2026-12-13
requirements:
  - PATCH-01
  - PATCH-02
  - PATCH-03
  - PATCH-04
---

# Phase 11 Learnings: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI

## Key Architectural Patterns

- **Bottom-of-DAG Baseline Isolation Wall**: `src/ets2_realism/baseline/` stays strictly below `normalize/`, `registry/`, `fetch/`, `package/`, `validate/`, `merge/`, `publish/`, `audit/`, and `cli/`. Transactional pre-commit build verification (`--verify-build`) is injected via a `Callable[[Path], None]` callback (`verify_build_fn`) from `cli/baseline_cmd.py`, preserving zero upward imports and locked permanently by `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls`.
- **Windows-Safe Sibling-Staged Atomic Refresh**: `refresh_baseline_bundle()` writes to a unique sibling directory (`tempfile.mkdtemp(dir=target.parent, prefix=".ets2r-baseline-stage-")`), runs pre-commit `verify_baseline_bundle()` and optional `verify_build_fn(staging_dir)`, swaps the 4 payload JSONs first and `manifest.json` last via per-file `os.replace()`, runs post-commit verification, and removes `staging_dir` unconditionally in `finally:`.
- **Stripped-Root HashFS v2 DLC Probing**: `probe_dlc_archives()` seeds `DLC_PROBE_SEEDED_PREFIXES` (`def/country`, `def/sign/board`, `locale`, plus `base/` variants) and direct `exists()` probes for `def/country*.sii`, escalates fatal archive diagnostics (`ProtectedPayloadError`, `UnsupportedCompressionError`, `ValueError`) while ignoring benign `unsupported_metadata`, and keeps `BaselineManifest` schema v1 byte-compatible via `legacy_country_audit_count`.
- **Baseline-Driven Country Invariants**: `validate/invariants.py` derives `leftside_traffic` and `imperial_units` parity directly from `BaselineCountry` across `True`/`False`/`None` (removing hardcoded `slug == "uk"` assumptions so Ireland DLC and future DLCs pass natively) and enforces a shared non-downgrade 5-axle 60t floor for Iceland across both Core and ProMods profiles.

## Execution & Tooling Notes

- **Windows Background Task Watchdog**: Long `pwsh` pytest commands (>45s) can occasionally miss exit notifications; pairing subagents with `schedule(..., TimerCondition=<id>)` watchdogs and checking `manage_task(Action="status")` prevents stalls in `waiting_for_dependents`.
- **Deep Code Review Follow-Ups**: Deep review (`11-REVIEW.md`) caught 5 non-blocking warnings (`WR-01`..`WR-05`) and 3 info items (`IN-01`..`IN-03`) — notably `manifest.file_sha256s` missing-key check, deterministic longest-first `_sanitize_host_paths()`, `slow_road` severity alignment with Core invariants, 3-part `def/country/<slug>.sii` DLC probe classification, and `find_repo_root(cache_root)` wheel/multi-checkout guard — tracked in `11-REVIEW-DISPOSITION.md` for optional `/gsd-code-review 11 --fix`.
