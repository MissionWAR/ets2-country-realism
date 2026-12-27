---
phase: "17"
slug: "4-edition-local-promods-workshop-auto-sync"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 17 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest >=9.2,<9.3` with `pytest-cov >=6,<8` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_steamcmd.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |
| **Static checks** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| **Estimated runtime** | ~15 seconds (quick) / ~35 seconds (full offline suite) |

---

## Sampling Rate

- **After every task commit:** Run targeted pytest file(s) + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Run `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short`
- **Before `/gsd-verify-work`:** Full offline suite + static checks + `git check-ignore -v state/promods_published.local.json` must be green
- **Max feedback latency:** 35 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 17-01-01 | 01 | 1 | PMSYNC-01 | T-17-01 | `prepare_steamcmd_upload(..., profile="promods")` validates under `profile="promods"` (`0` err/`0` warn) before staging strict 4-key VDF outside `contentfolder`; `profile="core"` rejects ProMods | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "promods or profile" -q --tb=short` | ✅ extend | ⬜ pending |
| 17-01-02 | 01 | 1 | PMSYNC-02 | T-17-02 | `LocalProModsLedger` (`schema_version: 1`, `extra="forbid"`) persists atomically to gitignored `state/promods_published.local.json`; refuses `published.json` target; `git check-ignore` exits `0` | unit + git | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -k "ledger or gitignore or git_isolation" -q --tb=short` | ❌ W0 | ⬜ pending |
| 17-01-03 | 01 | 1 | PMSYNC-04 | T-17-03 | 3-tier snapshot resolution enforces fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` (`ok and checksum_verified`), symlink/junction containment, strict `all` parity; changenotes `<= 8,000` UTF-8 bytes with zero path/username/`.scs` leakage | unit | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -k "snapshot or changenote" -q --tb=short` | ❌ W0 | ⬜ pending |
| 17-02-01 | 02 | 2 | PMSYNC-03 | T-17-04 | `publish/local_sync.py` + `publish/promods_sync.py` pass `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> merge/`), enforce pairwise-distinct 4-ID check, `require_all_packs=True` default, single-build restamp invariance, bidirectional Core/ProMods failure isolation, and `promods`-only Core/Git no-op | unit + AST | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_cli_scaffold.py -k "promods or scope or ast_dag or barrel" -q --tb=short` | ❌ W0 + ✅ extend | ⬜ pending |
| 17-03-01 | 03 | 3 | PMSYNC-01, PMSYNC-03 | T-17-05 | `cli/publish_cmd.py` wires `merge.build_promods_edition` via `ProModsBuildCallback`, rejects contradictory scope/smoke-probe flags, enforces opt-in ambient env guard, adds `--profile` to `steamcmd-prep`, zero credential flags | CLI + unit | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py tests/test_publish_steamcmd.py tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py -q --tb=short` | ✅ extend | ⬜ pending |
| 17-04-01 | 04 | 4 | PMSYNC-05 | T-17-06 | `scripts/local_workshop_sync.ps1` parses cleanly (PS 5.1 safe), resolves `$PSBoundParameters` (`CLI > env > JSON > default`), rejects all 8 `$forbiddenKeys`, rejects duplicate 4-IDs & invalid JSON bools via `_run_pwsh_redirected`; `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` pass `test_docs_sync.py` | launcher (`pwsh`) + doc sync | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py tests/test_docs_sync.py -k "windows_local_sync or cli_reference or docs" -q --tb=short` | ✅ extend | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_publish_promods_sync.py` — dedicated offline test suite for `PMSYNC-02`, `PMSYNC-03`, and `PMSYNC-04` (local ledger, AST purity, 3-tier fail-closed snapshot resolution, single-build manifest restamping, changenote synthesis & zero leakage, selective advancement, Core/ProMods failure isolation).
- [ ] Extend `tests/test_publish_steamcmd.py` — `PMSYNC-01` tests for `prepare_steamcmd_upload(..., profile="promods"|"core")` and CLI `publish steamcmd-prep --profile`.
- [ ] Extend `tests/test_publish_local_sync.py` — 4-edition orchestration, CLI scope/flag/DI tests, RUF022 barrel export assertions, and `_run_pwsh_redirected` PowerShell launcher tests for `PMSYNC-03` & `PMSYNC-05`.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live SteamCMD upload to Workshop items `3846827813` (ProMods Summer) & `3846828948` (ProMods Winter) + real ProMods `.scs` archive build | PMSYNC-03, PMSYNC-05 | Requires maintainer's local SteamCMD cached login session and local proprietary ProMods `.scs` archives (excluded from Git/CI per Option C IP boundary) | Run `scripts\local_workshop_sync.cmd -IncludeProMods -DryRun` first, inspect `promods-{summer,winter}-receipt.json` and `state/promods_published.local.json`, then run without `-DryRun` on Friday release window |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 35s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
