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
| 11-01-01 | 01 | 1 | PATCH-04 | T-11-01 | `probe_dlc_archives()` discovers stripped-root HashFS v2 `dlc_*.scs` payloads, keeps benign traffic files non-actionable, and propagates `ProtectedPayloadError`/`UnsupportedCompressionError`/`ValueError` | unit (TDD tracer) | `uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-01-02 | 01 | 1 | PATCH-03 | T-11-02, T-11-03 | `assert_safe_baseline_out_dir()` blocks `_ets2_realism_data`/`site-packages`/`dist-packages`/`ets2_realism` before `write_baseline_bundle()` writes and `extract_baseline()` blocks `raw_cache_dir` anywhere inside `find_repo_root()` | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline ruff format --check src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline basedpyright src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-02-01 | 02 | 1 | PATCH-02, PATCH-04 | T-11-04 | `validate/invariants.py` checks `leftside_traffic`/`imperial_units` against `BaselineCountry` parity (supporting Ireland), emits version-neutral diagnostics, and `validate/__init__.py` publicly re-exports `EXPECTED_CORE_COUNTRY_SLUGS` | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline basedpyright src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -k "expected_core_country_slugs or baseline_driven_leftside or version_neutral" -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-02-02 | 02 | 1 | PATCH-04 | T-11-05 | Shared `_violates_iceland_axle_floor()` enforces non-downgrade 5-axle 60t floor (`ETS2R-INV-ICELAND`) in both Core and ProMods validators while accepting `1.63+` axle upgrades | unit (TDD) | `uv run --offline ruff check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline ruff format --check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline basedpyright src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline python -u -m pytest -q tests/test_validate_invariants.py tests/test_validate_workshop.py tests/test_cli_scaffold.py -m "not local_ets2"` | ✅ | ⬜ pending |
| 11-03-01 | 03 | 2 | PATCH-01 | T-11-06 | `load_baseline_bundle()` rejects missing files, BOM, CRLF, and payload SHA-256 mismatches; bottom-of-DAG `diff_baseline_bundles()` diffs all 6 domains across synthetic `1.62 -> 1.63` + Ireland DLC installs | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ❌ W2 (created in 11-03-01) | ⬜ pending |
| 11-03-02 | 03 | 2 | PATCH-01 | T-11-07 | `render_baseline_diff_markdown()` emits deterministic LF-only Markdown with escaped cells and zero timestamps/host paths; full adjacency, severity-matrix, manifest-fallback, and ordering edges covered | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline ruff format --check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"` | ❌ W2 (created in 11-03-01) | ⬜ pending |
| 11-04-01 | 04 | 3 | PATCH-03 | T-11-08, T-11-10 | `resolve_refresh_out_dir()` resolves exclusively via `find_repo_root() / DEFAULT_BASELINE_REL` with `assert_safe_baseline_out_dir()`; `refresh_baseline_bundle()` handles non-blocking `BREAKING` update, idempotent `noop`, and fresh bootstrap | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/baseline/refresh.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/refresh.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ❌ W2 (created in 11-03-01) | ⬜ pending |
| 11-04-02 | 04 | 3 | PATCH-03 | T-11-09, T-11-10 | Sibling-staged atomic refresh runs pre-commit `verify_baseline_bundle()` & transactional `verify_build_fn`, swaps `manifest.json` last via `os.replace()`, cleans up in `finally:`, and `baseline/__init__.py` exports all 37 `RUF022`-sorted symbols | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline ruff format --check src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"` | ❌ W2 (created in 11-03-01) | ⬜ pending |
| 11-05-01 | 05 | 4 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 | T-11-11, T-11-12, T-11-13 | `cli/baseline_cmd.py` wires `baseline diff` & `baseline refresh`, exhaustive 5-point readiness checklist, atomic `--markdown`, transactional `--verify-build`, and `docs/CLI_REFERENCE.md` parser parity | CLI integration (tracer) | `uv run --offline ruff check src/ets2_realism/cli/baseline_cmd.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/cli/baseline_cmd.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_docs_sync.py tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ✅ / ❌ W2 | ⬜ pending |
| 11-05-02 | 05 | 4 | PATCH-02, PATCH-04 | T-11-14 | `tests/test_cli_scaffold.py` permanently locks `baseline/` AST DAG wall (`normalize`..`audit`, `cli`, `httpx`, `openpyxl`) and `baseline diff` `cli_pkg.resolve_bundled_path` monkeypatch seam | contract | `uv run --offline ruff check tests/test_cli_scaffold.py && uv run --offline ruff format --check tests/test_cli_scaffold.py && uv run --offline basedpyright tests/test_cli_scaffold.py && uv run --offline python -u -m pytest -q tests/test_cli_scaffold.py` | ✅ | ⬜ pending |
| 11-05-03 | 05 | 4 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 | T-11-11, T-11-12, T-11-13, T-11-14 | Full synthetic `1.63` + Ireland DLC E2E CLI regression suite (exit `0`/`1`/`2`, exhaustive `--check-registry`, real unmocked `--verify-build`, opt-in `@pytest.mark.local_ets2`), wheel packaging, and `audit taint` gate | E2E integration + contract | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_validate_invariants.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint` | ✅ / ❌ W2 | ⬜ pending |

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
