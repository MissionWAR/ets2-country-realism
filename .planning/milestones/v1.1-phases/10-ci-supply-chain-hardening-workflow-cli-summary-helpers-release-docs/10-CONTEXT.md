# Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs - Context

**Gathered:** 2026-12-07
**Status:** Ready for planning
**Scope:** Requirements `CI-01`, `CI-02`, `CI-03`, `CI-04`

<domain>
## Phase Boundary

Phase 10 hardens all three GitHub Actions workflows for supply-chain security, replaces every inline Python heredoc with unit-tested AST-quarantined CLI subcommands, wires Python 3.12 `sysmon` line-coverage and isolated external-CWD wheel smoke gates into CI, and synchronizes all v1.1 user/contributor documentation and project metadata. Specifically, it delivers:
- **Quarantined Workflow CLI Summary Subcommands (`CI-01`):** Implement `ets2-realism publish format-summary` (`src/ets2_realism/publish/workflow_summary.py`) and `ets2-realism audit format-summary` (`src/ets2_realism/audit/workflow_summary.py`) with dedicated unit/CLI tests (`tests/test_workflow_summary.py`), replacing all 6 inline Python heredocs across `.github/workflows/phase-a-release.yml` and `.github/workflows/osm-speed-audit.yml` while strictly preserving the `publish/` <-> `audit/` and `cli/audit_cmd.py`-only AST quarantine walls.
- **40-Char SHA-Pinned GitHub Actions & Universal Workflow Contract Gates (`CI-02`):** Pin every third-party `uses:` step (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`) across `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml` to verified immutable 40-character commit SHAs (with `# vX` comments), add `persist-credentials: false` to read-only checkouts (`ci.yml`, `osm-speed-audit.yml`), and enforce universal 40-char SHA pinning and zero inline Python (heredocs and `python -c`) across all workflows in contract tests.
- **CI Line-Coverage & Standalone Wheel Smoke Gates (`CI-03`):** Wire `COVERAGE_CORE=sysmon` `--cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` (preserving `not live_network`), an explicit standalone `ets2-realism audit taint` check, and an offline wheel build (`uv build --wheel --no-build-isolation --offline`) + isolated `/tmp` external-CWD 5-command pure-CLI smoke test into `.github/workflows/ci.yml`.
- **v1.1 Documentation & Config Sync (`CI-04`):** Synchronize `README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) with v1.1 standalone distribution (`uv tool install` / `pip install`), cross-platform path discovery, `--max-workers`, `--anchor-year`, `format-summary` subcommands, modular architecture, and CI coverage/wheel gates.

Out of scope for Phase 10 (deferred or explicitly excluded):
- Phase B full-auto SteamCMD Workshop publishing (`PUB-V2-01`, `PUB-V2-02` — deferred to `v2.0`).
- Python 3.12 `--cov-branch` under `sysmon` (revisit on Python 3.14+).
- Modifying `.planning/codebase/*.md` maps (managed separately by `/gsd-map-codebase`).
- Adding new GitHub automation files such as `.github/dependabot.yml` (not part of `CI-01`..`CI-04`).
- Changing `RealismSnapshot` `schema_version: 1`, SCS validation codes, or existing CLI flag contracts.

</domain>

<decisions>
## Implementation Decisions

### 1. Workflow CLI Summary Subcommands (`CI-01`)
- **D-01 — Quarantined Module Split & Defensive `fetch_summary.json` Parsing:**
  - Create `src/ets2_realism/publish/workflow_summary.py` importing **only** stdlib (`json`, `pathlib`, `collections.abc`, `typing`), `EXTENDED_GLOBAL_CURRENCIES` from `ets2_realism.normalize.currencies`, `_sanitize_markdown_inline` from `ets2_realism.publish.changelog`, and `PhaseAReleaseSummary` from `ets2_realism.publish.release`. Never import `ets2_realism.fetch` or `ets2_realism.audit`.
    - Parse `dist/fetch_summary.json` using defensive `dict` validation with typed extraction helpers (preserving legacy `tier1_feeds_*` fallback keys, ignoring extra fields, strictly rejecting non-object/corrupt JSON).
    - Parse `dist/release_summary.json` via `PhaseAReleaseSummary.model_validate_json(...)`.
    - Implement `render_fetch_step_summary_markdown(fetch_data)`, `render_release_pr_body_markdown(fetch_data)`, and `render_release_github_outputs(summary)` — preserving exact Markdown structure, `_sanitize_markdown_inline` escaping, >5 `extended_fx_alerts` rollup, and `stale_tier3_curated` rollup.
  - Create `src/ets2_realism/audit/workflow_summary.py` importing **only** stdlib, `OsmSpeedAuditReport` from `ets2_realism.audit.models`, and `_sanitize_markdown_inline` / `truncate_markdown_for_github_issue` from `ets2_realism.audit.osm_speeds` (**zero `publish/` imports**).
    - Parse `dist/audit/osm_speed_drift_report.json` via `OsmSpeedAuditReport.model_validate_json(...)`.
    - Implement `render_osm_audit_github_outputs(report)`, `render_osm_audit_step_summary_markdown(report, *, top_n=30)`, and `render_osm_audit_issue_body(markdown_text, *, max_chars=58_000, artifact_name="osm-speed-drift-report")`.
- **D-02 — Missing-File Semantics Across Modes:**
  - `ets2-realism publish format-summary --mode pr-body` degrades gracefully when `--fetch-summary` does not exist on disk, emitting the Maintainer Handoff Checklist without the `Circuit-Breaker & Staleness Alerts` section (matching existing `phase-a-release.yml` behavior).
  - All other modes (`publish format-summary` `step-summary` / `github-output` and `audit format-summary` `step-summary` / `github-output` / `issue-body`) fail fast with a clear stderr error and exit code `1` if their required input file is missing or invalid. Workflow steps retain shell `[ -f ... ]` guards on optional step summaries.
- **D-03 — `--out`, `--append`, and `GITHUB_OUTPUT` Injection Safety:**
  - When `--out` is omitted, write UTF-8 LF output to stdout.
  - When `--out` is provided without `--append`, write atomically via `_write_bytes_atomic` from `ets2_realism.cli._common` (UTF-8 no-BOM LF with trailing `\n`).
  - When `--out` is provided with `--append`, open directly in UTF-8 append mode (`newline="\n"`, creating parent dirs if needed) so runner-managed `$GITHUB_OUTPUT` / `$GITHUB_STEP_SUMMARY` file inodes are preserved rather than replaced.
  - Reject `--append` when `--out` is omitted (stderr error + exit code `1`).
  - Guard all emitted single-line `key=value` pairs in `github-output` modes against embedded `\r` or `\n` (raising `ValueError`), preventing `GITHUB_OUTPUT` key-injection breakout.
- **D-04 — Subpackage Re-Exports, CLI Flag Surface & Bounds Validation:**
  - Re-export all 3 `publish/workflow_summary.py` helpers in `src/ets2_realism/publish/__init__.py` and all 3 `audit/workflow_summary.py` helpers in `src/ets2_realism/audit/__init__.py`.
  - Register `publish format-summary` in `src/ets2_realism/cli/publish_cmd.py` (`--mode {step-summary,pr-body,github-output}`, `--fetch-summary`, `--release-summary`, `--out`, `--append`) and `audit format-summary` in `src/ets2_realism/cli/audit_cmd.py` (`--mode {step-summary,issue-body,github-output}`, `--report-json`, `--report-md`, `--max-chars`, `--artifact-name`, `--top-n`, `--out`, `--append`) — keeping `cli/audit_cmd.py` as the sole repo importer of `ets2_realism.audit`.
  - Validate `--max-chars > 0` and `--top-n >= 0` (fail fast with stderr error and exit code `1` on invalid values).

### 2. CI Coverage Gate & Standalone Wheel Smoke Step (`CI-03`)
- **D-05 — `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, Offline Marker Preservation & `audit taint`:**
  - In `.github/workflows/ci.yml`, set `COVERAGE_CORE: sysmon` and run:
    `uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`
    *(Explicitly including `not live_network` is mandatory because passing `-m` on the CLI overrides `pyproject.toml` `[tool.pytest.ini_options].addopts`.)*
  - Add an explicit `uv run --offline ets2-realism audit taint` step in `.github/workflows/ci.yml`.
  - Keep `.github/workflows/phase-a-release.yml` running fast un-instrumented `uv run --offline pytest -q --tb=short` inside its offline quality gate (zero `--cov` overhead on weekly releases).
- **D-06 — Single-Job Offline Wheel Build & Isolated `/tmp` 5-Command Pure-CLI Smoke Step:**
  - Add the offline wheel build and isolated external-CWD smoke test as steps inside the existing `quality` job in `.github/workflows/ci.yml` (reusing the warm `uv` cache and locked `.venv` with `hatchling`, zero duplicate runner spin-up).
  - Build the wheel offline to a dedicated output directory: `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`.
  - Install the built `.whl` offline into an isolated `/tmp` virtualenv (`uv venv` + `uv pip install --offline`), `cd` into a clean temp working directory completely outside `$GITHUB_WORKSPACE`, and execute **5 pure-CLI smoke commands** (with zero inline Python):
    1. `ets2-realism --version`
    2. `ets2-realism registry validate --json`
    3. `ets2-realism package build --edition summer --out-dir out`
    4. `ets2-realism validate local out/local/ETS2_Country_Realism_Core_Summer.zip`
    5. `ets2-realism compose-local --season summer --modlist empty_modlist.txt --mod-dir empty_mod --dry-run --json`

### 3. GitHub Actions SHA Pinning & Workflow Contracts (`CI-02`)
- **D-07 — Immutable 40-Char Commit SHAs Across All 3 Workflows:**
  - Pin every `uses:` reference (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`) across `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml` to verified 40-character commit SHAs with trailing `# vX` readability comments.
  - During execution, re-verify the 3 SHAs against GitHub on the `v4`/`v5` tag lines (updating if a newer patch commit exists on `v4`/`v5`), or fall back to the already-verified `v1.1-REFACTOR-CI.md` SHAs (`actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4`, `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5`, `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4`) if offline.
- **D-08 — Read-Only Checkout Hardening (`persist-credentials: false`):**
  - Add `with: persist-credentials: false` to `actions/checkout` in both read-only workflows (`.github/workflows/ci.yml` and `.github/workflows/osm-speed-audit.yml`) and enforce it in workflow contract tests.
  - Leave `actions/checkout` in `.github/workflows/phase-a-release.yml` without `persist-credentials: false` because it pushes `release/phase-a-weekly` via `git push --force`.
- **D-09 — Universal Workflow Contract Tests & Dedicated `tests/test_workflow_summary.py`:**
  - In `tests/test_publish_workflow.py`, enforce across **every** `*.yml` / `*.yaml` file under `.github/workflows/`:
    1. Universal 40-char SHA pinning (`^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}(?:\s+#.*)?$`).
    2. Universal zero inline Python (`_extract_embedded_python_snippets(run_blocks) == []`, covering both heredocs and `python -c` single/double-quoted forms).
    3. Exact `ets2-realism publish format-summary` and `ets2-realism audit format-summary` CLI invocations replacing the legacy heredoc assertions (`def _sanitize(`, etc.).
  - In `tests/test_cli_scaffold.py`, update `test_ci_workflow_configuration()` in lockstep to verify `ci.yml`'s SHA-pinned `checkout`/`setup-uv`, `persist-credentials: false`, `COVERAGE_CORE: sysmon`, `-m "not live_network and not local_ets2 and not local_promods"`, `--cov=ets2_realism`, `--cov-fail-under=85`, `--no-cov-on-fail`, `uv build --wheel --no-build-isolation --offline`, isolated external-CWD smoke commands, and `ets2-realism audit taint`.
  - Create `tests/test_workflow_summary.py` with thorough unit + CLI coverage of all 6 `format-summary` modes (`publish` + `audit`), Markdown injection neutralization (`<script>`, `![img](...)`, `[link](...)`, `|`, `` ` ``), `GITHUB_OUTPUT` newline rejection, >5 `extended_fx_alerts` rollup, `stale_tier3_curated` rollup, missing-file fallback (`pr-body`) vs fail-fast (other modes), `--out` atomic overwrite vs `--append` (and `--append` without `--out` rejection), `--max-chars` / `--top-n` validation, and 58,000-char line-boundary truncation.

### 4. v1.1 Release Documentation & Config Sync (`CI-04`)
- **D-10 — Standalone-First User Docs & Full v1.1 Documentation Sync:**
  - Update `README.md` and `docs/USER_GUIDE.md` to lead with standalone installation runnable from any working directory (`uv tool install git+https://github.com/MissionWAR/ets2-country-realism.git`, `pip install git+https://github.com/MissionWAR/ets2-country-realism.git`, and local `.whl` install), removing v1.0 "run from repository root" restrictions, and placing `git clone` + `uv sync --locked` in a clearly separated **From Source / Contributors** subsection.
  - Perform a full v1.1 refresh of `docs/CLI_REFERENCE.md` and `docs/USER_GUIDE.md`: version `0.1.0` -> `1.1.0`, bundled read-only data defaults (`_ets2_realism_data` + `paths.py`), cross-platform Steam/ETS2 auto-discovery (`winreg`, `SHGetKnownFolderPath`, `libraryfolders.vdf`, Linux XDG/Flatpak/Snap/Proton, macOS), `--anchor-year` (including strict `--snapshot` mutual exclusion), `--max-workers`, `publish format-summary`, and `audit format-summary` (100% synced with `build_parser()`).
  - Perform a full v1.1 refresh of `docs/ARCHITECTURE.md` and `CONTRIBUTING.md`: `paths.py` stdlib-only leaf, `_ets2_realism_data` wheel bundling, modular `cli/` package (`cli/audit_cmd.py` sole `audit/` importer, top-of-DAG `cli/` wall), 3-module single-pass `validate/` (`_manifest.py`, `_contents.py`, `workshop.py`), `sii/format.py`, 5-stage `merge/compose.py`, 6-stage concurrent `fetch/pipeline.py` (`_HostLimitedTransport`, 5 active Tier 2 portals, open `CC BY 4.0` D2 `fuel_prices_eu`, `excluded_providers` FX), quarantined `publish/workflow_summary.py` & `audit/workflow_summary.py`, SHA-pinned CI workflows, `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, `live_network` marker / `test_live_canaries.py`, automated `uv.lock` GPL-free gate, and offline wheel build/smoke commands.
- **D-11 — `.planning/config.json` Project Code & Staleness Verification:**
  - Update `.planning/config.json` `"project_code"` from `"ETS2V2"` to `"ETS2R"` only — keep `build_command`, `test_command`, and all other config fields intact.
  - Keep `.planning/codebase/*.md` untouched (managed separately by `/gsd-map-codebase`).
  - Verify zero stale `0.1.0`, `src/ets2_realism/cli.py`, or hardcoded `D:\` workstation path references remain across the 5 updated documentation files (`README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md`).

### Agent's Discretion
- Exact internal typed-dict extraction helper names inside `src/ets2_realism/publish/workflow_summary.py` and exact shell temp-dir cleanup (`trap 'rm -rf ...' EXIT`) inside `.github/workflows/ci.yml`'s wheel smoke step.
- Exact organization and parametrization of test cases inside `tests/test_workflow_summary.py`.
- Exact prose/table formatting in `README.md`, `CONTRIBUTING.md`, and `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md` (subject to factual accuracy against the Phase 6–10 codebase and clean UTF-8 no-BOM LF hygiene).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or executing Phase 10:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v1.1 standalone distribution & CI hardening goals, clean-room/license invariants.
- `.planning/REQUIREMENTS.md` — Requirements `CI-01`, `CI-02`, `CI-03`, `CI-04` and Out-of-Scope boundaries (`--cov-branch` excluded on Python 3.12, `PUB-V2-01`/`02` deferred to v2.0).
- `.planning/ROADMAP.md` — Phase 10 goal, 4 success criteria, research skip note, and milestone completion criteria.
- `.planning/STATE.md` — Locked v1.0 and v1.1 decisions across Phases 6–9 (including `90.31%` sysmon coverage baseline).

### v1.1 Research Blueprints
- `.planning/research/v1.1-SUMMARY.md` — Section `2.5` (Verified 40-char Action SHAs & Quarantine-Safe CLI Summary Subcommands) and Section `4` (Cross-Cutting Pitfalls & Constraints).
- `.planning/research/v1.1-REFACTOR-CI.md` — Sections `3.3` (CI `--cov` config & threshold) and `4.1`–`4.3` (40-char Action SHA pinning, `publish/workflow_summary.py` & `audit/workflow_summary.py` contracts, workflow replacements, lockstep test updates, and docs/config chores).

### Existing Workflows, Source, Tests & Docs
- `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`
- `pyproject.toml`, `.planning/config.json`
- `src/ets2_realism/cli/__init__.py`, `src/ets2_realism/cli/_common.py`, `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/audit_cmd.py`
- `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/publish/release.py`
- `src/ets2_realism/audit/__init__.py`, `src/ets2_realism/audit/models.py`, `src/ets2_realism/audit/osm_speeds.py`
- `tests/test_publish_workflow.py`, `tests/test_cli_scaffold.py`, `tests/test_wheel_packaging.py`
- `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/changelog.py:62-75` — Already defines `_sanitize_markdown_inline(text, *, max_len=240)` and `_EXTENDED_FX_ALERT_ROLLUP_THRESHOLD = 5`; `publish/workflow_summary.py` reuses `_sanitize_markdown_inline` directly, eliminating both duplicated `_sanitize()` copies in `phase-a-release.yml`.
- `src/ets2_realism/audit/osm_speeds.py` — Already defines `_sanitize_markdown_inline`, `DEFAULT_GITHUB_ISSUE_MAX_CHARS = 58_000`, and `truncate_markdown_for_github_issue()`; `audit/workflow_summary.py` reuses them directly with zero imports from `publish/`.
- `src/ets2_realism/cli/_common.py` — Already provides `_write_bytes_atomic()` and `_make_help_handler()` for atomic `--out` writes and CLI parser registration.
- `tests/test_publish_workflow.py:15-46,161-176` — Already provides `_extract_run_blocks()` and `_extract_embedded_python_snippets()` (extend `inline_c_re` to match both single- and double-quoted `python -c` invocations when asserting zero embedded Python across all workflows).

### Established Patterns & Live Seams
- **AST Quarantine Walls (`tests/test_cli_scaffold.py`):** `publish/` is forbidden from importing `fetch/`, `merge/`, `audit/`, `httpx`, `openpyxl`; `audit/` is forbidden from importing `package/`, `merge/`, `publish/`, `validate/`, `openpyxl`; and inside `src/ets2_realism/cli/`, **only** `cli/audit_cmd.py` may import `ets2_realism.audit`. Any new modules (`publish/workflow_summary.py`, `audit/workflow_summary.py`) are automatically scanned by `test_phase5_ast_dag_isolation_walls()`.
- **Pytest `-m` Override Trap (`pyproject.toml:82`):** `[tool.pytest.ini_options].addopts` sets `["-ra", "--strict-markers", "-m", "not live_network"]`. Passing `-m "not local_ets2 and not local_promods"` in `ci.yml` would override `addopts` and enable `live_network` tests; `ci.yml` MUST pass `-m "not live_network and not local_ets2 and not local_promods"`.
- **Standalone Wheel Packaging (`tests/test_wheel_packaging.py`):** `uv build --wheel --no-build-isolation --offline` is already proven via locked dev `hatchling>=1.27,<2` and `_ets2_realism_data`, making the `ci.yml` isolated `/tmp` `uv venv` + `uv pip install --offline` 5-command pure-CLI smoke step fast and deterministic.

### Integration Points
- `src/ets2_realism/cli/publish_cmd.py` (`register_publish_parser`) — Adds the `format-summary` subcommand alongside `release`.
- `src/ets2_realism/cli/audit_cmd.py` (`register_audit_parser`) — Adds the `format-summary` subcommand alongside `osm-speeds` and `taint`.
- `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml` — Updated in lockstep with `tests/test_publish_workflow.py` and `tests/test_cli_scaffold.py`.

</code_context>

<specifics>
## Specific Ideas

- Ensure `publish format-summary` and `audit format-summary` preserve exact output compatibility with existing GitHub Actions step outputs (`any_changed`, `snapshots_changed`, `summer_changed`, `winter_changed`, `changed_editions`, `force_run`; `unacknowledged_drift_count`, `acknowledged_difference_count`), step summary headings/rollups, PR handoff checklist, and 58,000-char truncated rolling issue body.
- Ensure `ci.yml`'s external-CWD wheel smoke step runs purely through the installed `ets2-realism` console script from a temp directory outside `$GITHUB_WORKSPACE` with zero inline Python.

</specifics>

<deferred>
## Deferred Ideas

- Automated GitHub Actions SHA bump automation (e.g., `.github/dependabot.yml` for `github-actions`) — outside `CI-01`..`CI-04` scope; candidate for a future maintenance task.
- Ratcheting `--cov-fail-under` above `85%` (e.g., `88%`) — can be evaluated after observing `ubuntu-latest` CI coverage across consecutive runs.
- Refreshing `.planning/codebase/*.md` architecture/stack/integrations maps — handled separately via `/gsd-map-codebase`.
- Phase B full-auto SteamCMD Workshop publishing (`PUB-V2-01`, `PUB-V2-02`) — deferred to `v2.0`.

</deferred>

---

*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Context gathered: 2026-12-07*
