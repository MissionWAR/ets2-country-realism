# Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-07
**Phase:** 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
**Areas discussed:** Workflow CLI summary subcommands, CI coverage gate & wheel smoke step, GitHub Actions SHA pinning & workflow contracts, v1.1 release documentation & config sync

---

## Workflow CLI summary subcommands

### Q1: Parsing `dist/fetch_summary.json` across the `publish/` -> `fetch/` AST wall

| Option | Description | Selected |
|--------|-------------|----------|
| Defensive dict parsing with typed extraction helpers | Mirrors current heredoc resilience (supports legacy `tier1_feeds_*` fallback keys, ignores extra fields, strictly rejects non-object/corrupt JSON) | ✓ |
| Minimal local Pydantic model (`extra="ignore"`) | Typed attribute access for alert/counter fields while AST-decoupled from `fetch/` | |
| Strict local Pydantic model (`extra="forbid"`) | Fails hard if `fetch_summary.json` gains or omits any field compared to the local copy | |

**User's choice:** Defensive dict parsing with typed extraction helpers
**Notes:** `release_summary.json` uses `PhaseAReleaseSummary.model_validate_json()`, and `osm_speed_drift_report.json` uses `OsmSpeedAuditReport.model_validate_json()`.

### Q2: Missing input file behavior across modes

| Option | Description | Selected |
|--------|-------------|----------|
| Graceful fallback only for `publish format-summary --mode pr-body` | Emit Maintainer Handoff Checklist without alerts when `--fetch-summary` is missing; fail fast (exit 1) if required input files are missing in `step-summary`, `github-output`, or `issue-body` modes | ✓ |
| Strict missing-file error in all modes unless `--allow-missing-fetch-summary` | Forces callers to opt into partial PR bodies explicitly | |
| Graceful no-op in `step-summary` and `pr-body` | Exit 0 with empty output whenever input file is missing | |

**User's choice:** Graceful fallback only for `publish format-summary --mode pr-body`
**Notes:** Workflows retain `[ -f ... ]` shell guards around optional step-summary steps.

### Q3: `--out`, `--append`, and `github-output` newline safety

| Option | Description | Selected |
|--------|-------------|----------|
| Atomic overwrite by default (`_write_bytes_atomic`), direct UTF-8 LF append with `--append`, reject `--append` without `--out`, guard `github-output` against `\r`/`\n` | Preserves runner-managed `$GITHUB_OUTPUT`/`$GITHUB_STEP_SUMMARY` inodes while keeping standalone writes atomic and injection-safe | ✓ |
| Simple non-atomic `write_text`/`open("a")` and ignore `--append` without `--out` | Simpler handler, less strict flag validation | |
| You decide | Use cleanest pattern consistent with `cli/_common.py` | |

**User's choice:** Atomic overwrite by default (`_write_bytes_atomic`), direct UTF-8 LF append with `--append`, reject `--append` without `--out`, and guard `github-output` values against `\r`/`\n`
**Notes:** Ensures runner-managed files aren't unlinked/replaced and prevents `GITHUB_OUTPUT` line-injection breakout.

### Q4: Package exports and numeric flag validation

| Option | Description | Selected |
|--------|-------------|----------|
| Re-export all 6 render helpers from `publish/__init__.py` and `audit/__init__.py`, validate `--max-chars > 0` / `--top-n >= 0` | Matches every other subpackage's public API pattern while preserving strict `publish/` <-> `audit/` isolation | ✓ |
| Keep `workflow_summary.py` helpers module-private | Narrower package surface; `cli/*_cmd.py` imports submodules directly | |
| You decide | Follow existing `publish/` and `audit/` export conventions | |

**User's choice:** Re-export all 6 render helpers from `publish/__init__.py` and `audit/__init__.py`, and validate `--max-chars > 0` / `--top-n >= 0`
**Notes:** Keeps `cli/audit_cmd.py` as the sole repo importer of `ets2_realism.audit`.

---

## CI coverage gate & wheel smoke step

### Q1: Line-coverage threshold in `.github/workflows/ci.yml`

| Option | Description | Selected |
|--------|-------------|----------|
| Keep `--cov-fail-under=85` | Matches `CI-03` & `ROADMAP.md` verbatim with headroom for Windows-only branches not executed on `ubuntu-latest` | ✓ |
| Ratchet to `--cov-fail-under=88` | Tighter floor (~2 points below Phase 9's `90.31%` Windows baseline) | |
| Keep `--cov-fail-under=85` and record `ubuntu-latest` percentage for future ratchet | Same floor with explicit follow-up tracking | |

**User's choice:** Keep `--cov-fail-under=85`
**Notes:** Safe non-flaky floor across Linux CI runners.

### Q2: Wheel build & external-CWD smoke job structure

| Option | Description | Selected |
|--------|-------------|----------|
| Steps inside the existing `quality` job | Reuses warm `uv` cache and synced `.venv` (`hatchling`), avoids duplicate runner spin-up | ✓ |
| Separate parallel `wheel-smoke` job | Distinct GitHub Checks status badge at the cost of a second checkout + sync | |
| You decide | Pick cleanest layout for `ci.yml` | |

**User's choice:** Steps inside the existing `quality` job
**Notes:** Keeps `ci.yml` simple and well inside `timeout-minutes: 15`.

### Q3: External-CWD wheel smoke CLI commands

| Option | Description | Selected |
|--------|-------------|----------|
| Full 5-command pure-CLI smoke from `/tmp` | `--version`, `registry validate --json`, `package build --edition summer`, `validate local`, and `compose-local --dry-run --json` (zero inline Python) | ✓ |
| Lean 4-command pure-CLI smoke from `/tmp` | `--version`, `registry validate --json`, `package build --edition summer`, and `validate local` | |
| Minimal 2-command smoke | `--version` + `registry validate --json` only | |

**User's choice:** Full 5-command pure-CLI smoke from `/tmp`
**Notes:** Uses `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`, isolated `uv venv` + `uv pip install --offline`, and clean `/tmp` CWD outside `$GITHUB_WORKSPACE`.

### Q4: Offline pytest marker filter, `phase-a-release.yml` coverage overhead, and standalone `audit taint`

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit `-m "not live_network and not local_ets2 and not local_promods"` + `--cov` + explicit `ets2-realism audit taint` in `ci.yml`; keep `phase-a-release.yml` un-instrumented | Prevents CLI `-m` from overriding `addopts` `not live_network` and keeps weekly release runs fast | ✓ |
| Same `ci.yml` pytest flags without separate `audit taint` step | Relies solely on `tests/test_license_taint_gate.py` | |
| Run `--cov` in both `ci.yml` and `phase-a-release.yml` | Identical coverage gate everywhere at slight runtime cost on weekly releases | |

**User's choice:** Explicit `-m "not live_network and not local_ets2 and not local_promods"` + `--cov` + explicit `ets2-realism audit taint` in `ci.yml`; keep `phase-a-release.yml` running fast un-instrumented `uv run --offline pytest -q --tb=short`
**Notes:** Caught critical pytest `addopts` override hazard where omitting `not live_network` from `-m` would accidentally run live network canaries in CI.

---

## GitHub Actions SHA pinning & workflow contracts

### Q1: Sourcing 40-char commit SHAs for `actions/checkout`, `astral-sh/setup-uv`, and `actions/upload-artifact`

| Option | Description | Selected |
|--------|-------------|----------|
| Re-verify the 3 SHAs against GitHub during execution (updating if `v4`/`v5` moved to a newer patch commit), fallback to verified `v1.1-REFACTOR-CI.md` SHAs if offline | Guarantees real, current SHAs on `v4`/`v5` lines without major-version churn | ✓ |
| Use the exact 3 SHAs from `v1.1-REFACTOR-CI.md` verbatim | Zero network lookup, 100% deterministic offline | |
| Upgrade to newer major versions (`v5`/`v6`+) | Picks up newer runner versions with major-version behavior review | |

**User's choice:** Re-verify the 3 SHAs against GitHub during execution, falling back to `v1.1-REFACTOR-CI.md` SHAs if offline
**Notes:** All pins keep `# vX` trailing comments for readability.

### Q2: `persist-credentials: false` on read-only checkouts

| Option | Description | Selected |
|--------|-------------|----------|
| Set `persist-credentials: false` on `actions/checkout` in `ci.yml` and `osm-speed-audit.yml` (and assert in workflow tests); leave `phase-a-release.yml` untouched | Hardens both read-only workflows without breaking `git push --force origin HEAD:release/phase-a-weekly` | ✓ |
| Keep `actions/checkout` without `persist-credentials: false` across all 3 workflows | Minimal diff focused strictly on SHA pinning | |
| You decide | Apply standard read-only checkout hardening where safe | |

**User's choice:** Set `persist-credentials: false` on `actions/checkout` in `ci.yml` and `osm-speed-audit.yml` (asserted in tests); leave `phase-a-release.yml` untouched
**Notes:** Aligns with standard GitHub Actions / Zizmor supply-chain hardening.

### Q3: Scope of universal SHA pinning and zero-inline-Python contract tests

| Option | Description | Selected |
|--------|-------------|----------|
| Enforce both universal 40-char SHA pinning AND zero inline Python (heredocs + `python -c`) across every `.github/workflows/*.yml` file | Prevents any workflow from reintroducing mutable tags or untestable inline Python | ✓ |
| Universal SHA pinning everywhere; zero inline Python only in `phase-a-release.yml` and `osm-speed-audit.yml` | Allows inline `python -c` in `ci.yml` if desired | |
| SHA pinning + zero heredocs (allowing short `python -c`) | Narrower inline-Python restriction | |

**User's choice:** Enforce both universal 40-char SHA pinning AND zero inline Python (both heredocs and `python -c`) across every `.github/workflows/*.yml` file
**Notes:** Cleanly matches the pure-CLI wheel smoke step chosen for `ci.yml`.

### Q4: Split of workflow contract assertions between `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Update `test_ci_workflow_configuration()` in `tests/test_cli_scaffold.py` for `ci.yml` v1.1 gates; `tests/test_publish_workflow.py` owns universal all-workflows SHA-pinning, zero-inline-Python, and `format-summary` CLI invocation tests | Preserves existing test organization while eliminating mutable-tag and heredoc coupling | ✓ |
| Move all `ci.yml` assertions into `tests/test_publish_workflow.py` | Single test file for all `.github/workflows/*.yml` contracts | |
| You decide | Organize cleanly without duplicating brittle assertions | |

**User's choice:** Update `test_ci_workflow_configuration()` in `tests/test_cli_scaffold.py` for `ci.yml` v1.1 gates, while `tests/test_publish_workflow.py` owns universal all-workflows SHA-pinning, zero-inline-Python, and `format-summary` CLI invocation tests
**Notes:** Plus net-new `tests/test_workflow_summary.py` for full unit/CLI coverage of all 6 summary modes.

---

## v1.1 release documentation & config sync

### Q1: Standalone vs from-source installation instructions in `README.md` & `docs/USER_GUIDE.md`

| Option | Description | Selected |
|--------|-------------|----------|
| Lead with standalone `uv tool install git+https://github.com/MissionWAR/ets2-country-realism.git` and `pip install git+https://...` (plus local `.whl`) runnable from any directory; separate "From Source / Contributors" subsection for `git clone` + `uv sync --locked` | Gives players frictionless any-directory installation without implying PyPI publication | ✓ |
| Keep `git clone` + `uv sync --locked` primary and standalone install secondary | Conservative delta on existing Quick Start | |
| Assume future PyPI package name with GitHub URL footnote | Risks broken copy-paste commands before PyPI publication | |

**User's choice:** Lead with standalone `uv tool install git+https://github.com/MissionWAR/ets2-country-realism.git` and `pip install git+https://...` (plus local `.whl` option) runnable from any directory, with `git clone` + `uv sync --locked` in a clearly separated "From Source / Contributors" subsection
**Notes:** Removes obsolete v1.0 tip requiring repo-root CWD.

### Q2: Depth of `docs/CLI_REFERENCE.md` and `docs/USER_GUIDE.md` v1.1 refresh

| Option | Description | Selected |
|--------|-------------|----------|
| Full v1.1 CLI & User Guide sync | Update `0.1.0` -> `1.1.0`, bundled read-only defaults, cross-platform Steam/ETS2 discovery, `--anchor-year` (+ `--snapshot` exclusion), `--max-workers`, `publish format-summary`, and `audit format-summary` | ✓ |
| Minimal delta patch | Add only new commands/flags without auditing older descriptions | |
| You decide | Ensure every flag, default, and command matches live v1.1 CLI | |

**User's choice:** Full v1.1 CLI & User Guide sync
**Notes:** 100% synced with `build_parser()`.

### Q3: Depth of `docs/ARCHITECTURE.md` and `CONTRIBUTING.md` v1.1 refresh

| Option | Description | Selected |
|--------|-------------|----------|
| Full v1.1 Architecture & Contributing sync | Update `ARCHITECTURE.md` for `paths.py`, `_ets2_realism_data`, modular `cli/`, 3-module single-pass `validate/`, `sii/format.py`, 5-stage `compose.py`, 6-stage concurrent `fetch/pipeline.py`, quarantined `workflow_summary.py`, SHA-pinned CI; update `CONTRIBUTING.md` with `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, `live_network` canaries, GPL-free `uv.lock` gate, and offline wheel build/smoke commands | ✓ |
| Targeted CI & module-tree patch | Update only component diagram and add `--cov-fail-under=85` command | |
| You decide | Keep factually accurate against Phase 6–10 codebase | |

**User's choice:** Full v1.1 Architecture & Contributing sync
**Notes:** Brings contributor docs completely in line with v1.1 reality.

### Q4: `.planning/config.json` & documentation staleness sweep scope

| Option | Description | Selected |
|--------|-------------|----------|
| Update `.planning/config.json` `"project_code"` (`"ETS2V2"` -> `"ETS2R"`) only, keep `.planning/codebase/*.md` untouched, and verify zero stale `0.1.0`, `src/ets2_realism/cli.py`, or `D:\` workstation paths in the 5 updated docs | Cleanly scoped to `CI-04` without slowing local GSD runs or touching `/gsd-map-codebase` outputs | ✓ |
| Also update `config.json` `test_command` to run `--cov=ets2_realism --cov-fail-under=85` | Slower locally, matches CI verbatim | |
| You decide | Keep `config.json` strictly to `project_code` and audit 5 docs for staleness | |

**User's choice:** Update `.planning/config.json` `"project_code"` (`"ETS2V2"` -> `"ETS2R"`) only, keep `.planning/codebase/*.md` untouched, and verify zero stale `0.1.0`, `src/ets2_realism/cli.py`, or `D:\` workstation paths remain in the 5 updated docs
**Notes:** Local `test_command` stays fast and un-instrumented.

---

## Agent's Discretion

- Internal typed extraction helper names in `publish/workflow_summary.py` and temp-dir cleanup shell idioms in `ci.yml`.
- Organization and parametrization of `tests/test_workflow_summary.py`.
- Prose/table formatting across the 5 synchronized docs.

## Deferred Ideas

- `.github/dependabot.yml` for automated GitHub Actions SHA updates (outside `CI-01`..`CI-04`).
- Ratcheting `--cov-fail-under` above `85%` after observing live `ubuntu-latest` CI coverage.
- Refreshing `.planning/codebase/*.md` via `/gsd-map-codebase`.
- Phase B full-auto SteamCMD Workshop publishing (`PUB-V2-01`, `PUB-V2-02` — `v2.0`).
