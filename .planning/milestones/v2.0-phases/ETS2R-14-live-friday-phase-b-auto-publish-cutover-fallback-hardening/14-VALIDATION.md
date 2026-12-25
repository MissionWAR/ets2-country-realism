---
phase: "14"
slug: "live-friday-phase-b-auto-publish-cutover-fallback-hardening"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-21"
audited: "2026-12-25"
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`COVERAGE_CORE=sysmon`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_publish_gate.py tests/test_publish_steamcmd.py tests/test_publish_ledger.py tests/test_publish_local_sync.py tests/test_workflow_summary.py tests/test_docs_sync.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |
| **Full suite command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short --cov=ets2_realism --cov-fail-under=85` |
| **Estimated runtime** | ~145 seconds (quick, 218 tests on Windows) / ~15 min (full coverage suite, 1,015+ tests) |

---

## Sampling Rate

- **After every task commit:** Targeted test module(s) for touched area + `uv run --offline ruff check && uv run --offline basedpyright`
- **After every plan wave:** Full quick publish + docs + scaffold test suite (`tests/test_publish_*.py`, `tests/test_workflow_summary.py`, `tests/test_cli_scaffold.py`, `tests/test_docs_sync.py`)
- **Before `/gsd-verify-work`:** Full offline suite + coverage floor (`--cov-fail-under=85`) + `uv run --offline ets2-realism audit taint --json` + PowerShell AST syntax check on `scripts/local_workshop_sync.ps1`
- **Max feedback latency:** 45 seconds (targeted module) / 145 seconds (combined Phase 14 quick suite)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 14-01-01 | 01 | 1 | PUB-07 (`D-13`) | T-14-01 | `allow_core_anomalies=True` bypasses Core fetch/price anomalies ONLY; Offline SCS Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`) and `ETS2R-INV-LICENSE-TAINT` remain unconditionally blocking (`exit_code=2`) | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_gate.py -q --tb=short` | ✅ | ✅ green |
| 14-01-02 | 01 | 1 | Folded (`D-05`) | T-14-02, T-14-03 | `cached_login` rejects passwords, TOTP secrets, and `config_vdf`; preserves native SteamCMD cache; resolves relative/bare executable paths (`CR-04`); emits clear refresh diagnostic on expired cache; scrubs output | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -q --tb=short` | ✅ | ✅ green |
| 14-02-01 | 02 | 2 | PUB-06 (`D-10`, `D-11`) | T-14-04–T-14-06 | Selective `finalize_published_ledger()` advances only confirmed `ok==True` editions in Phase B; `--phase-a-handoff` refuses receipts and promotes clean Phase A candidates; sanitized `alert-issue` and `pr-body` renderers strip untrusted HTML/Markdown, cap length at `58,000` chars (`WR-05`), and keep zero circular imports | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_ledger.py tests/test_workflow_summary.py -q --tb=short` | ✅ | ✅ green |
| 14-03-01 | 03 | 3 | Folded (`D-06`–`D-08`) | T-14-07–T-14-10 | `publish/local_sync.py` preserves AST DAG walls (zero `fetch`/`merge`/`audit`/`httpx`/`openpyxl` imports, zero `print`/`logging`), enforces `--branch master` (`CR-02`), bundle symlink/containment guards (`CR-03`), idempotent SHA skip, total-failure protection (`WR-01`), opt-in `--git-commit`/`--git-push` (never `--force`), and UTF-8 no-BOM clean-room `scripts/local_workshop_sync.{ps1,cmd}` using `ConvertFrom-Json` (`WR-02`, `PS1_AST_OK`) | unit + CLI + contract | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py tests/test_cli_scaffold.py -q --tb=short` | ✅ | ✅ green |
| 14-04-01 | 04 | 3 | PUB-06, PUB-07 | T-14-11–T-14-14 | 4-job `.github/workflows/phase-a-release.yml` enforces `vars.ENABLE_CLOUD_PHASE_B` opt-in, least-privilege job permissions, `persist-credentials: false` on read-only jobs, zero Steam secrets in `build-and-validate`/`finalize-release`, `fetch_rc` capture (`CR-01`), `schedule \|\| refs/heads/master` ref guards (`WR-04`), 40-char SHA pins, zero inline Python, zero `${{ }}` in `run:`, dormant `workshop-spike.yml` | contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q --tb=short` | ✅ | ✅ green |
| 14-05-01 | 05 | 4 | PUB-06, PUB-07 | T-14-15, T-14-16, T-14-SC | `docs/CLI_REFERENCE.md` matches live `build_parser()` 100%, `docs/WORKSHOP_PUBLISHING.md` documents local sync + PS 5.1-compatible Task Scheduler (`WR-03`) + opt-in cloud Phase B, zero taint (`233` files, `0` violations), coverage >= 85% (`91.44%`) | contract + full suite | `uv run --offline python -u -m pytest tests/test_docs_sync.py -q --tb=short` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_publish_local_sync.py` — stubs and unit/CLI/hygiene contract tests for `publish/local_sync.py`, `ets2-realism publish local-sync`, `scripts/local_workshop_sync.{ps1,cmd}`, and `.gitignore` entry
- [x] Extend existing test suites: `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`, and `tests/test_publish_workflow.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Windows `scripts/local_workshop_sync.cmd` execution against real `steamcmd.exe` cached login and `gh run download` | Folded (`D-05`–`D-08`) | Requires live interactive Windows user profile with cached SteamCMD credentials and authenticated `gh` CLI | Run `scripts\local_workshop_sync.cmd -DryRun` on maintainer PC after Phase 14 implementation; verify bundle download, Offline SCS validation, and dry-run VDF staging |
| Live GitHub Actions `workflow_dispatch` with `dry_run: true` on `phase-a-release.yml` | PUB-06, PUB-07 | Requires live GitHub Actions runner | Trigger `workflow_dispatch` with `dry_run: true`, `target_edition: all`; verify `build-and-validate` succeeds and `finalize-release` is skipped with zero side effects |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 45s (targeted) / 145s (full 218-test Phase 14 quick suite)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-12-25

## Validation Audit 2026-12-25

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
