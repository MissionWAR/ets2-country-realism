# Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-13
**Phase:** 11-ets2-game-patch-drift-detector-baseline-refresh-cli
**Areas discussed:** Baseline directory versioning & refresh target, Drift severity, --fail-on-drift & DLC probing, Refresh safety guards & --verify-build ordering, Baseline-driven validation & 1.63+ invariants

---

## Baseline directory versioning & refresh target

### Q1: Target directory behavior on ETS2 1.63+ major.minor version bumps

| Option | Description | Selected |
|--------|-------------|----------|
| Update DEFAULT_BASELINE_REL in place + emit 5-file migration checklist on major.minor bump | Keeps 1.62.x updates zero-churn and wheel packaging intact; prints exact 5-file checklist on major.minor bump | ✓ |
| Create versioned sibling directory (`data/baselines/ets2_<major.minor>_def`) | Avoids mutating 1.62 files, but leaves paths.py/pyproject.toml/wheels pointing at stale 1.62 until updated | |
| Migrate now to a version-agnostic directory (`data/baselines/ets2_def`) | Eliminates future renames, but adds churn across paths.py, pyproject.toml, and 10+ tests now | |

**User's choice:** Update `DEFAULT_BASELINE_REL` in place + emit 5-file migration checklist on `major.minor` bump.

### Q2: Behavior when `baseline refresh` detects `BREAKING` drift

| Option | Description | Selected |
|--------|-------------|----------|
| Write refreshed JSONs and surface BREAKING findings + checklist | Refreshing clean-room baselines is step 1 on patch day; git diff and `--dry-run` protect review | ✓ |
| Block overwrite on BREAKING drift unless `--force` / `--allow-breaking` is passed | Prevents mutating baselines until explicitly acknowledged | |
| You decide | Pick whichever fits CLI ergonomics best | |

**User's choice:** Write refreshed JSONs and surface `BREAKING` findings + checklist.

### Q3: Default `--out-dir` resolution when omitted on `baseline refresh`

| Option | Description | Selected |
|--------|-------------|----------|
| Resolve via `find_repo_root() / DEFAULT_BASELINE_REL`; fail fast requiring explicit `--out-dir` outside a checkout | Never creates stray `./data/baselines/` dirs or touches `_ets2_realism_data` | ✓ |
| Fall back to CWD-relative `Path(DEFAULT_BASELINE_REL)` outside a checkout | Matches `baseline extract` while still blocking `_ets2_realism_data` | |
| You decide | Pick the cleanest safe default | |

**User's choice:** Resolve via `find_repo_root() / DEFAULT_BASELINE_REL`; fail fast requiring explicit `--out-dir` outside a checkout.

### Q4: Byte-identical baseline & non-existent explicit `--out-dir` handling

| Option | Description | Selected |
|--------|-------------|----------|
| Clean no-op (exit 0, no disk writes) when identical; allow fresh bootstrap if explicit `--out-dir` does not exist yet | Preserves mtimes on unchanged runs, still honors `--verify-build`, supports first-time bootstrap | ✓ |
| Reject non-existent `--out-dir` (require `baseline extract` first), no-op when identical | Enforces refresh strictly updates an existing baseline directory | |
| You decide | Pick the most ergonomic behavior | |

**User's choice:** Clean no-op when identical (still honoring `--verify-build`); allow fresh bootstrap for non-existent explicit `--out-dir`.

---

## Drift severity, --fail-on-drift & DLC probing

### Q1: Severities triggering exit code `2` under `--fail-on-drift`

| Option | Description | Selected |
|--------|-------------|----------|
| Fail (exit 2) on `BREAKING` or `ACTION_REQUIRED` drift (plus `--check-registry` findings when enabled), ignoring pure `INFO` | Avoids false alarms from cosmetic paintjob DLCs or vanilla `fuel_price` tweaks | ✓ |
| Fail (exit 2) on ANY drift including `INFO` | Strict change detector | |
| Default to `ACTION_REQUIRED`+`BREAKING` plus `--min-severity` flag | Tunable strictness | |

**User's choice:** Fail (exit `2`) on `BREAKING` or `ACTION_REQUIRED` drift (plus `--check-registry` findings when enabled), ignoring pure `INFO`.

### Q2: `--check-registry` default behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Opt-in `--check-registry` on `baseline diff`; automatic post-refresh checklist in `baseline refresh` | Matches `PATCH-02` verbatim and keeps plain `baseline diff` focused on pure archive drift | ✓ |
| Run registry cross-check by default on `baseline diff` (with `--no-check-registry` to skip) | Surfaces unmapped boards/countries on every `baseline diff` | |
| You decide | Choose the cleaner CLI ergonomics | |

**User's choice:** Opt-in `--check-registry` on `baseline diff`; automatic post-refresh checklist in `baseline refresh`.

### Q3: Expanded stripped-root HashFS v2 `dlc_*.scs` probing vs committed `1.62` `manifest.json`

| Option | Description | Selected |
|--------|-------------|----------|
| Add structured `probe_dlc_archives(game_dir)` in `extractor.py` distinguishing real payloads from benign `traffic.*.sii`, keeping `BaselineManifest` schema v1 unchanged | Zero false `BREAKING` alarms on 9 existing 1.62 traffic DLCs; zero forced edits to committed `1.62` `manifest.json` | ✓ |
| Add `probe_dlc_archives(game_dir)` AND an optional `dlc_payload_audit` field on `BaselineManifest` | Persists structured per-DLC breakdown on future refreshes | |
| Tighten `_is_dlc_country_path()` and update committed `1.62` `manifest.json` now | Single field, but mutates committed 1.62 baseline bytes in Phase 11 | |

**User's choice:** Add structured `probe_dlc_archives(game_dir)` distinguishing real payloads from benign `traffic.*.sii`, keeping committed `BaselineManifest` schema v1 unchanged.

### Q4: Extra input/output flags on `baseline diff`

| Option | Description | Selected |
|--------|-------------|----------|
| Include both `--markdown PATH` and `--candidate-baseline-dir PATH` (mutually exclusive with `--game-dir`) | Supports saving patch-day Markdown notes and offline bundle-vs-bundle diffing | ✓ |
| Include `--markdown PATH` only | Always extracts live from `--game-dir` | |
| Keep strictly minimal flags | Smallest CLI footprint | |

**User's choice:** Include both `--markdown PATH` and `--candidate-baseline-dir PATH`.

---

## Refresh safety guards & --verify-build ordering

### Q1: `--verify-build` execution order

| Option | Description | Selected |
|--------|-------------|----------|
| Run `--verify-build` BEFORE atomic commit (against staged temp baseline) | Transactional: build/validator failure leaves live baseline untouched | ✓ |
| Run `--verify-build` AFTER atomic commit | Writes refreshed JSONs first, then returns exit 1 if downstream laws/totems fail | |
| You decide | Pick whichever is safer for patch-day workflows | |

**User's choice:** Run `--verify-build` BEFORE atomic commit (against staged temp baseline).

### Q2: `--raw-cache-dir` guard scope

| Option | Description | Selected |
|--------|-------------|----------|
| Block `--raw-cache-dir` anywhere inside `find_repo_root()` in `extract_baseline()`, and omit `--raw-cache-dir` from `baseline refresh` | Forces raw `.sii`/`.sui` caches outside repo checkout and keeps refresh strictly JSON-only | ✓ |
| Block `--raw-cache-dir` anywhere inside `find_repo_root()` AND expose `--raw-cache-dir` on `baseline refresh` | Same repo-root protection with single-pass raw dump option | |
| Block tracked repo paths but allow gitignored subdirs | Depends on `.gitignore` staying intact | |

**User's choice:** Block `--raw-cache-dir` anywhere inside `find_repo_root()` in `extract_baseline()`, and omit `--raw-cache-dir` from `baseline refresh`.

### Q3: `_ets2_realism_data` / `site-packages` write guard placement

| Option | Description | Selected |
|--------|-------------|----------|
| Enforce in shared helper called by both `baseline refresh` and `write_baseline_bundle()` | Protects both `baseline refresh` and `baseline extract` from mutating installed packages | ✓ |
| Enforce only inside `baseline refresh` | Keeps low-level `write_baseline_bundle()` unrestricted | |
| You decide | Pick safer architectural placement | |

**User's choice:** Enforce in a shared helper called by both `baseline refresh` and `write_baseline_bundle()`.

### Q4: Cross-platform atomic write mechanism

| Option | Description | Selected |
|--------|-------------|----------|
| Sibling staging dir + pre-commit `verify_baseline_bundle()` (& optional `--verify-build`) + per-file `os.replace()` (`manifest.json` last) + post-commit `verify_baseline_bundle()` | 100% Windows-safe even when an editor/terminal has `data/baselines/` open | ✓ |
| Full sibling directory swap (`target -> .bak`, `staging -> target`, rollback on error) | Atomic directory rename, though Windows throws `PermissionError` on open folder handles | |
| You decide | Choose the most reliable Windows + Linux mechanism | |

**User's choice:** Sibling staging dir + pre-commit `verify_baseline_bundle()` (& optional `--verify-build`) + per-file `os.replace()` (`manifest.json` last) + post-commit `verify_baseline_bundle()`.

---

## Baseline-driven validation & 1.63+ invariants

### Q1: `leftside_traffic` and `imperial_units` validation in `validate/invariants.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Pure baseline-driven parity (`candidate == baseline`) | Zero hardcoded country allowlists; supports Ireland and any future DLC automatically | ✓ |
| Baseline parity PLUS European LHD/imperial sanity allowlist | Catches hypothetical corrupted baseline but adds an allowlist to maintain | |
| You decide | Pick whichever is cleaner and safer for 1.63+ | |

**User's choice:** Pure baseline-driven parity (`candidate.leftside_traffic == baseline.leftside_traffic` and `candidate.imperial_units == baseline.imperial_units`).

### Q2: `ETS2R-INV-ICELAND` and `1.62` diagnostic copy in `validate/invariants.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Keep `ETS2R-INV-ICELAND` enforcing `>= _ICELAND_AXLES` floor and make diagnostic messages version-neutral | Preserves v1.0 Iceland regression guard while staying safe if SCS raises Iceland's axles in 1.63+ | ✓ |
| Keep exact equality and leave existing `1.62` diagnostic strings untouched | Minimal diff | |
| You decide | Pick what preserves all existing tests while staying 1.63-safe | |

**User's choice:** Keep `ETS2R-INV-ICELAND` enforcing `>= _ICELAND_AXLES` floor and make diagnostic messages version-neutral (verifying existing test string assertions).

### Q3: `--check-registry` comparison against `EXPECTED_CORE_COUNTRY_SLUGS`

| Option | Description | Selected |
|--------|-------------|----------|
| Full 5-point readiness checklist including `EXPECTED_CORE_COUNTRY_SLUGS` drift | Surfaces every file needing update on 1.63+ / Ireland DLC in one deterministic checklist | ✓ |
| Strict 4-point checklist matching `PATCH-02` literally | Mentions `EXPECTED_CORE_COUNTRY_SLUGS` only in major.minor migration note | |
| You decide | Pick the most complete deterministic checklist | |

**User's choice:** Full 5-point readiness checklist including `EXPECTED_CORE_COUNTRY_SLUGS` drift.

### Q4: Phase 11 regression test suite scope (`PATCH-04`)

| Option | Description | Selected |
|--------|-------------|----------|
| Full offline synthetic 1.63 + Ireland DLC + stripped-root HashFS v2 suite + opt-in `@pytest.mark.local_ets2` smoke test | 100% CI offline coverage + optional real Steam install check | ✓ |
| Offline synthetic tests only | No new `@pytest.mark.local_ets2` test | |
| You decide | Choose best test coverage balance | |

**User's choice:** Full offline synthetic `1.63` + Ireland DLC + stripped-root HashFS v2 suite + opt-in `@pytest.mark.local_ets2` smoke test.

---

## Agent's Discretion

- Exact Pydantic field names and internal helper structure in `baseline/diff.py` and `baseline/refresh.py`
- Exact Markdown table layout and terminal formatting
- Exact synthetic stripped-root HashFS v2 archive test helper structure

## Deferred Ideas

None — discussion stayed within Phase 11 scope.
