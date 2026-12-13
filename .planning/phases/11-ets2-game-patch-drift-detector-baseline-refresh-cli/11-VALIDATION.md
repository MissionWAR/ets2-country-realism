---
phase: "11"
slug: "ets2-game-patch-drift-detector-baseline-refresh-cli"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-13"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` |
| **Full suite command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Estimated runtime** | ~10 seconds (quick) / ~75 seconds (full offline suite with `session_core_editions`) |

---

## Sampling Rate

- **After every task commit:** Run `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"`
- **After every plan wave:** Add `tests/test_validate_invariants.py` and `tests/test_wheel_packaging.py`
- **Before `/gsd-verify-work`:** Full suite must be green + `ets2-realism audit taint`
- **Max feedback latency:** 15 seconds (quick) / 90 seconds (full suite)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-01 | 01 | 1 | PATCH-04 | T-11-01 | `probe_dlc_archives()` propagates `ProtectedPayloadError`/`UnsupportedCompressionError` and distinguishes benign traffic files from real DLC payloads | unit | `uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-01-02 | 01 | 1 | PATCH-03 | T-11-02 | `assert_safe_baseline_out_dir()` blocks `_ets2_realism_data`/`site-packages`/`ets2_realism` and `extract_baseline()` blocks `--raw-cache-dir` anywhere in `repo_root` | unit | `uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py -k "raw_cache or guard or safe" -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-01-03 | 01 | 1 | PATCH-04 | T-11-03 | `validate/invariants.py` checks `leftside_traffic`/`imperial_units` against baseline parity and enforces non-downgrade Iceland 5-axle 60t floor | unit | `uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-02-01 | 02 | 2 | PATCH-01 | T-11-04 | Pure bottom-of-DAG 6-domain `diff_baseline_bundles()` + `load_baseline_bundle()` + `render_baseline_diff_markdown()` with strict Pydantic models | unit | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -k "diff" -m "not local_ets2"` | ❌ W0 | ⬜ pending |
| 11-02-02 | 02 | 2 | PATCH-03 | T-11-05 | Atomic sibling-staged `refresh_baseline_bundle()` commits `manifest.json` last, verifies SHA-256 pre/post-commit, aborts cleanly on `verify_build_fn` failure | unit | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -k "refresh or guard or verify_build" -m "not local_ets2"` | ❌ W0 | ⬜ pending |
| 11-03-01 | 03 | 3 | PATCH-01, PATCH-02, PATCH-03 | T-11-06 | `cli/baseline_cmd.py` exposes `baseline diff` (`--check-registry`, `--json`, `--markdown`, `--candidate-baseline-dir`, `--fail-on-drift` exit `2`) & `baseline refresh` (`--dry-run`, `--verify-build`, `--json`) + `docs/CLI_REFERENCE.md` parity | CLI integration | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not local_ets2"` | ❌ W0 / ✅ | ⬜ pending |
| 11-04-01 | 04 | 4 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 | T-11-07 | Full synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 regression suite, AST DAG wall lock for `baseline/`, and standalone wheel packaging check | integration + contract | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py -m "not local_ets2"` | ❌ W0 / ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_baseline_diff_refresh.py` — offline regression suite covering `PATCH-01`, `PATCH-02`, `PATCH-03`, and `PATCH-04` (synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 `dlc_ireland.scs` + benign `dlc_traffic_only.scs` + unmapped `gas_ie_hvo.sii` + protected/unsupported DLC error propagation + atomic refresh/rollback + site-packages/`repo_root` guards + opt-in `@pytest.mark.local_ets2` smoke test).
- [ ] Extend `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` — add `"baseline": frozenset({"normalize", "registry", "fetch", "package", "validate", "merge", "publish", "audit", "cli"})` to `wall_specs`.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Steam ETS2 `1.62+` install smoke check (`ets2-realism baseline diff --check-registry`) | PATCH-01, PATCH-02, PATCH-04 | Copyrighted SCS `.scs` game archives cannot be shipped in CI; automated tests cover synthetic HashFS v2 equivalents offline. | Locally with ETS2 installed, run `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m local_ets2` and `uv run --offline ets2-realism baseline diff --check-registry`. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s (quick) / 90s (full)
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
