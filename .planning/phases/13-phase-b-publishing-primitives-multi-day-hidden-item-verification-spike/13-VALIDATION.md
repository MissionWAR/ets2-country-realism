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
| 13-01-01 | 01 | 1 | PUB-01 | T-13-01 | Strict 4-key VDF omits `title`/`description`/`previewfile`/`visibility`, rejects `publishedfileid <= 0` and non-LF control chars, enforces outside-`contentfolder` guard and `<= 8,000` UTF-8 bytes changenote, 5-char RFC 6238 Steam Guard TOTP with 0 new PyPI deps | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "totp or vdf or changenote or prep" -q` | ❌ W0 | ⬜ pending |
| 13-02-01 | 02 | 1 | PUB-02 | T-13-02 | Post-bootstrap (`+quit` before TOTP) dual-mode runner writes `0600` temp `+runscript` & isolated `0700` `HOME` `config.vdf`, overwrites & unlinks in `finally:`, emits `::add-mask::`, scrubs all secrets/TOTP/hex tokens, enforces `exit_code == 0` AND `Success.` + `publishedfileid` proof | unit (mocked subprocess) | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "runner or scrub or receipt or auth" -q` | ❌ W0 | ⬜ pending |
| 13-03-01 | 03 | 1 | PUB-03 | T-13-03 | Core-vs-Extended anomaly gate blocks Core 36 feed outages, Core `±25%` price-spike trips, `> 6` runtime Core fallbacks, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`, taint), allows benign Tier 3 / extended FX / committed `prices.lock.json`, preserves AST DAG wall | unit + CLI + AST wall | `uv run --offline python -u -m pytest tests/test_publish_gate.py tests/test_cli_scaffold.py -k "gate or ast_dag" -q` | ❌ W0 | ⬜ pending |
| 13-04-01 | 04 | 2 | PUB-04 | T-13-04 | Selective per-edition `finalize-ledger` advances `state/published.json` ONLY for `receipt.ok == True` editions (verifying `payload_sha256` & `package_version`), preserves failed/missing editions for idempotent partial-publish recovery | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_gate.py tests/test_publish_release.py -k "finalize_ledger or ledger or release" -q` | ❌ W0 / ✅ | ⬜ pending |
| 13-05-01 | 05 | 2 | PUB-05 | T-13-05 | `.github/workflows/workshop-spike.yml` 2-job isolation (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`), 40-char SHA pins, zero `${{` in `run:`, zero inline Python, `persist-credentials: false`, `contents: read`, dormant commented cron, native `steamcmd_linux.tar.gz`, `docs/WORKSHOP_PUBLISHING.md` clean of taint | workflow contract + taint | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q && uv run --offline ets2-realism audit taint` | ✅ extend | ⬜ pending |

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
