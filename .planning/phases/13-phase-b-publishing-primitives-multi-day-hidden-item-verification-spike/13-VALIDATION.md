---
phase: "13"
slug: "phase-b-publishing-primitives-multi-day-hidden-item-verification-spike"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-20"
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` (`pyproject.toml:71-79`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.run]` with `core = "sysmon"`, CI `--cov-fail-under=85`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py -q --tb=short` |
| **Full suite command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q --tb=short && uv run --offline ets2-realism audit taint` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run --offline ruff check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py -q --tb=short`
- **After every plan wave:** Run `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green + `uv run --offline ets2-realism audit taint` + `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-fail-under=85` + `git diff uv.lock` empty
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 13-01-01 | 01 | 1 | PUB-01 | T-13-01..T-13-04 | Tracer slice: stdlib 5-char Steam Guard TOTP (`totp.py`) + strict 4-key update VDF (`vdf.py`, omitting `title`/`description`/`previewfile`/`visibility`, rejecting `publishedfileid <= 0`, outside `contentfolder`) + `<= 8,000`-byte plain-text changenote from real `CHANGELOG_SUMMER.md` + `dir` staging | unit + integration | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py -k "tracer" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-01-02 | 01 | 1 | PUB-01 | T-13-02..T-13-05 | `--layout zip` deterministic `universal.zip` staging, symlink/junction & overlap guards, `validate_workshop_package()` re-verification, backslash/quote escaping, non-LF control-char rejection, multi-byte UTF-8 `<= 8,000`-byte truncation | unit + integration | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py -k "vdf or changenote or layout or staging or tracer" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-01-03 | 01 | 1 | PUB-01 | T-13-01, T-13-SC | Verified RFC 6238 Steam Guard TOTP vectors (`GG5F5`/`PV9M4`/`PY4YB`), `<5s` 30s boundary wait, secret-safe error handling, AST DAG wall, `ruff`, `basedpyright`, taint audit, `uv.lock` untouched | unit + AST + quality | `uv run --offline ruff check src/ets2_realism/publish/totp.py src/ets2_realism/publish/vdf.py tests/test_publish_steamcmd.py && uv run --offline ruff format --check src/ets2_realism/publish/totp.py src/ets2_realism/publish/vdf.py tests/test_publish_steamcmd.py && uv run --offline basedpyright src/ets2_realism/publish/totp.py src/ets2_realism/publish/vdf.py tests/test_publish_steamcmd.py && uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py tests/test_cli_scaffold.py -k "totp or vdf or changenote or tracer or layout or staging or isolated_targets or ast_dag" -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ❌ W0 / ✅ | ⬜ pending |
| 13-02-01 | 02 | 1 | PUB-03 | T-13-06..T-13-09 | Tracer slice: DAG-clean `publish/gate.py` passes real committed `state/prices.lock.json` (7 seeded `SEEDED_LOCKFILE_SOURCES` Core entries excluded) with `exit_code == 0` and zero `fetch/` imports | unit + AST wall | `uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_cli_scaffold.py -k "tracer or ast_dag" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 / ✅ | ⬜ pending |
| 13-02-02 | 02 | 1 | PUB-03 | T-13-07 | Core-vs-Extended boundary matrix: exact `6` allows vs `7` blocks runtime Core fallbacks, EC WOB fallback recovery allows vs both failed blocks, Core `±25%` price-spike/bounds/FX errors block, benign Tier 3 & extended-FX notices allow | unit | `uv run --offline python -u -m pytest -q tests/test_publish_gate.py -k "fallback or ec_wob or core_price or aliases or benign or fetch_ok or tracer" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-02-03 | 02 | 1 | PUB-03 | T-13-06, T-13-08, T-13-09, T-13-SC | Offline SCS Validator blocking (`00001`–`00010`, `WARN 00001`/`00002`, taint, empty reports), fail-closed corrupt/BOM/`bool`-for-`int` JSON guards, `RUF022` `__all__` hygiene, AST DAG wall, `ruff`, `basedpyright`, taint audit | unit + AST + quality | `uv run --offline ruff check src/ets2_realism/publish/gate.py tests/test_publish_gate.py && uv run --offline ruff format --check src/ets2_realism/publish/gate.py tests/test_publish_gate.py && uv run --offline basedpyright src/ets2_realism/publish/gate.py tests/test_publish_gate.py && uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ❌ W0 / ✅ | ⬜ pending |
| 13-03-01 | 03 | 2 | PUB-02 | T-13-10..T-13-14 | Tracer slice: post-bootstrap (`+quit` before TOTP) `publish/steamcmd.py` runner, `0600` shredded `+runscript`, `on_dynamic_secret` ordering, scrubbed `SteamCmdPublishReceipt(ok=True)` | unit (mocked subprocess) | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py -k "tracer_end_to_end_steamcmd" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-03-02 | 03 | 2 | PUB-02 | T-13-10..T-13-13 | Isolated `0700` temp `HOME` `config_vdf` fallback (never touches real `HOME`), zero-overwrite-before-unlink shredding on timeout/`OSError`, runscript injection rejection, longest-first secret/`ConnectCache`/hex `>=32` scrubbing | unit (mocked subprocess) | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py -k "config_vdf or shred or chmod or injection or scrub or tracer_end_to_end_steamcmd" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-03-03 | 03 | 2 | PUB-02 | T-13-14, T-13-15, T-13-SC | Single-line `Committing update...Success.`, non-command-echo `publishedfileid` & post-run VDF parity proof, empty stdout rejection, non-retry auth failure classification, AST DAG wall, `ruff`, `basedpyright`, taint audit | unit + AST + quality | `uv run --offline ruff check src/ets2_realism/publish/steamcmd.py tests/test_publish_steamcmd.py && uv run --offline ruff format --check src/ets2_realism/publish/steamcmd.py tests/test_publish_steamcmd.py && uv run --offline basedpyright src/ets2_realism/publish/steamcmd.py tests/test_publish_steamcmd.py && uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ❌ W0 / ✅ | ⬜ pending |
| 13-04-01 | 04 | 3 | PUB-04 | T-13-16 | Tracer slice: backward-compatible `EditionReleaseResult.candidate_state` decoupled from `write_state` + selective Summer-only `finalize_published_ledger()` advancing `state/published.json` (`schema_version: 1`) | unit + integration | `uv run --offline python -u -m pytest -q tests/test_publish_gate.py -k "tracer_release_candidate_state" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-04-02 | 04 | 3 | PUB-04 | T-13-16..T-13-18 | Partial-publish idempotent retry, `snapshot_changed`-only update, empty receipts no-op, `[winter, summer]` receipt-order invariance, duplicate/stale/cross-edition replay rejection | unit | `uv run --offline python -u -m pytest -q tests/test_publish_gate.py -k "finalize_ledger or tracer_release_candidate_state" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-04-03 | 04 | 3 | PUB-04 | T-13-16, T-13-19, T-13-SC | Crash-safe atomic `write_published_ledger()` & selective changelog promotion (zero `.tmp` leftovers on `OSError`/`KeyboardInterrupt`), Phase A backward compatibility, acyclic `publish/ledger.py` AST hygiene, `ruff`, `basedpyright`, taint audit | unit + integration + quality | `uv run --offline ruff check src/ets2_realism/publish/release.py src/ets2_realism/publish/ledger.py tests/test_publish_gate.py tests/test_publish_release.py && uv run --offline ruff format --check src/ets2_realism/publish/release.py src/ets2_realism/publish/ledger.py tests/test_publish_gate.py tests/test_publish_release.py && uv run --offline basedpyright src/ets2_realism/publish/release.py src/ets2_realism/publish/ledger.py tests/test_publish_gate.py tests/test_publish_release.py && uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_publish_release.py tests/test_publish_ledger.py tests/test_workflow_summary.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ❌ W0 / ✅ | ⬜ pending |
| 13-05-01 | 05 | 4 | PUB-01..PUB-04 | T-13-22, T-13-23 | Tracer slice: `publish/__init__.py` barrel (`RUF022`), sanitized `render_publish_receipt_step_summary_markdown()`, `publish gate` CLI (`0`/`2`/`1`), and `publish format-summary --mode receipt-summary` (inode-preserving `--append`) | CLI + unit | `uv run --offline ruff check src/ets2_realism/publish/workflow_summary.py src/ets2_realism/publish/__init__.py src/ets2_realism/cli/publish_cmd.py tests/test_workflow_summary.py tests/test_publish_gate.py && uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_workflow_summary.py -k "tracer_cli_publish_gate or receipt_step_summary or test_publish_barrel_exports" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 / ✅ | ⬜ pending |
| 13-05-02 | 05 | 4 | PUB-01, PUB-02 | T-13-20, T-13-21, T-13-23 | `publish steamcmd-prep` (`dir`/`zip`) & `publish steamcmd-run` CLI: zero credential argv flags (env-only), flushed `::add-mask::` under `GITHUB_ACTIONS=true`, unconditional `--receipt-out` persistence, `0`/`1` exit codes | CLI + security | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py -k "cli_publish_steamcmd" -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 | ⬜ pending |
| 13-05-03 | 05 | 4 | PUB-01..PUB-04 | T-13-23, T-13-SC | `publish finalize-ledger` CLI, Wave 4 `docs/CLI_REFERENCE.md` live-parser sync (`tests/test_docs_sync.py`), 6-subcommand inventory, full Wave 4 `ruff`/`basedpyright`/pytest/AST DAG/taint gate | CLI + docs-sync + quality | `uv run --offline ruff check src/ets2_realism/publish/workflow_summary.py src/ets2_realism/publish/__init__.py src/ets2_realism/cli/publish_cmd.py tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_workflow_summary.py && uv run --offline ruff format --check src/ets2_realism/publish/workflow_summary.py src/ets2_realism/publish/__init__.py src/ets2_realism/cli/publish_cmd.py tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_workflow_summary.py && uv run --offline basedpyright src/ets2_realism/publish/workflow_summary.py src/ets2_realism/publish/__init__.py src/ets2_realism/cli/publish_cmd.py tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_workflow_summary.py && uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_workflow_summary.py tests/test_publish_release.py tests/test_publish_ledger.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ❌ W0 / ✅ | ⬜ pending |
| 13-06-01 | 06 | 5 | PUB-05 | T-13-24..T-13-28 | Tracer slice: dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA pins, native `steamcmd_linux.tar.gz`, zero `${{` in `run:`, zero inline Python, `contents: read`, `persist-credentials: false`) | workflow contract | `uv run --offline python -u -m pytest -q tests/test_publish_workflow.py -k "test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene" -m "not live_network and not local_ets2 and not local_promods"` | ✅ | ⬜ pending |
| 13-06-02 | 06 | 5 | PUB-05 | T-13-28 | `docs/WORKSHOP_PUBLISHING.md` local Friday upload + optional `workshop-sandbox` spike + `game.log.txt` & `mod_items_data.sii` backup + `421800` re-adoption runbook + `docs/CLI_REFERENCE.md` cross-link (`tests/test_docs_sync.py`) | docs-sync | `uv run --offline python -u -m pytest -q tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ | ⬜ pending |
| 13-06-03 | 06 | 5 | PUB-05 | T-13-24..T-13-28, T-13-SC | Extended `tests/test_publish_workflow.py` job-isolation/dormant-cron/taint guards + full Phase 13 offline gate (`ruff`, `basedpyright`, full offline `pytest --cov-fail-under=85`, `audit taint --json`, untouched `pyproject.toml`/`uv.lock`/`phase-a-release.yml`) | workflow contract + full suite | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-fail-under=85 && uv run --offline ets2-realism audit taint --json && git diff --exit-code pyproject.toml uv.lock .github/workflows/phase-a-release.yml` | ✅ extend | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_publish_steamcmd.py` — stubs for `PUB-01` & `PUB-02` (TOTP vectors/window guard, 4-key VDF, 56.8 KB changenote truncation, `--layout dir`/`zip` prep, dual-mode mocked SteamCMD runner, `0600` shredding, scrubbing, allowlisted diagnostics, receipt proof, CLI `steamcmd-prep` & `steamcmd-run`)
- [ ] `tests/test_publish_gate.py` — stubs for `PUB-03` & `PUB-04` (Core-vs-Extended anomaly gate matrix, committed `prices.lock.json` pass case, `0`/`2`/`1` CLI exit codes, selective `finalize-ledger` partial-publish recovery, stale receipt rejection, selective changelog promotion, step summary rendering)
- [ ] Extend `tests/test_publish_workflow.py` — stubs for `PUB-05` contract assertions for `.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Multi-day (`>= 2–3` consecutive days) hidden (`visibility: 2`) test Workshop upload on `ubuntu-latest`, Workshop metadata preservation check, ETS2 `1.62+` `game.log.txt` (`0` `[unit]`/`[mods]` errors), `SCS Workshop Uploader` (`421800`) GUI re-adoption after backing up & clearing `mod_items_data.sii` | PUB-05 | Requires live Steam publisher credentials in GitHub Environment `workshop-sandbox`, external Steam Workshop backend across multiple days, and local Steam ETS2 `1.62+` + `SCS Workshop Uploader` (`421800`) GUI (maintainer-gated per D-12) | Maintainer provisions `workshop-sandbox` secrets (`STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET` or `STEAM_CONFIG_VDF`, `STEAM_SANDBOX_ITEM_ID`), triggers `.github/workflows/workshop-spike.yml` across `>= 2–3` consecutive days, and follows the verification checklist in `docs/WORKSHOP_PUBLISHING.md` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
