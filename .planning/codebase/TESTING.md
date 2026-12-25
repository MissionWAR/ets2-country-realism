---
last_mapped_commit: fc0737e7d6e48474331f16c17967ccfa76788d4d
last_mapped_at: 2026-12-13
---
# Testing Patterns

**Analysis Date:** 2026-12-13

## Test Framework

**Runner:**
- `pytest` (`>=9.2,<9.3`, declared in `[dependency-groups].dev` of `pyproject.toml`)
- Config: `pyproject.toml` under `[tool.pytest.ini_options]` (`testpaths = ["tests"]`, `pythonpath = ["src"]`, `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`)
- Coverage plugin: `pytest-cov` (`>=6,<8`) with Python 3.12 PEP 669 `sysmon` core (`[tool.coverage.run]` sets `core = "sysmon"`, `branch = false`, `source = ["ets2_realism"]`, `omit = ["*/__main__.py"]`)

**Assertion Library:**
- Native `pytest` `assert` statements and `pytest.raises(...)` (no third-party assertion wrappers)

**Run Commands:**
```bash
# Default offline test run (deselects live_network via pyproject.toml addopts)
uv run --offline pytest

# CI-parity offline suite with >=85% line coverage gate (must retain `not live_network`)
COVERAGE_CORE=sysmon uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail

# Single test module (unbuffered recommended on Windows)
uv run --offline python -u -m pytest tests/test_validate_workshop.py

# Opt-in live HTTPS canary suite (requires network access)
uv run python -u -m pytest -m live_network -v tests/test_live_canaries.py

# Local ETS2 1.62 / ProMods integration checks (requires local game/mod archives)
uv run --offline pytest -m local_ets2
uv run --offline pytest -m local_promods
```

**Important Marker Caveat:**
- Passing `-m` on the CLI overrides `pyproject.toml`'s default `addopts` (`-m "not live_network"`). Always include `not live_network` in any custom `-m` expression intended for offline or CI execution.

## Test File Organization

**Location:**
- Separate flat `tests/` directory at the repository root (zero subdirectories under `tests/`).

**Naming:**
- Name test modules `tests/test_<domain>[_<aspect>].py` mirroring `src/ets2_realism/<domain>/` (53 `test_*.py` modules containing 626 test functions / 882 collected test cases including parametrized variants).
- Place shared session fixtures in `tests/conftest.py` and shared path constants / anti-mutation helpers in `tests/_fixtures.py`.

**Structure:**
```
tests/
├── __init__.py
├── _fixtures.py                    # REPO_ROOT/data paths, SessionBaselines, clone_workshop, rebuild_zip_with_mutations, SHA-256 guards
├── conftest.py                     # 4 session-scoped read-only fixtures with teardown SHA-256 guards
├── test_audit_osm_speeds.py        # OSM speed drift parser, Overpass/Taginfo mocks, audit CLI
├── test_baseline_*.py              # Committed baseline contracts (@local_ets2) & synthetic HashFS extractor
├── test_cli_scaffold.py            # CLI parser, AST DAG isolation walls, zero-GPL audit, CI workflow contract
├── test_compose_local.py           # Combo composer end-to-end & @local_promods audit
├── test_docs_sync.py               # Documentation/CLI/link/hygiene sync regression tests
├── test_fetch_*.py                 # Hardened HTTP transport, FX, EU/global Tier 1, Tier 2 portals, full pipeline
├── test_license_taint_gate.py      # Clean-room taint scanner & ETS2R-INV-LICENSE-TAINT gate
├── test_live_canaries.py           # 30 opt-in @live_network HTTPS canary tests
├── test_merge_*.py                 # Aliases, load order, policy, scanner
├── test_normalize_*.py             # FX cross-validation & fuel normalization/lockfile
├── test_package_*.py               # Core edition builder, icons/metadata, SII synthesis
├── test_paths_discovery.py         # Stdlib paths.py bundled asset & cross-platform ETS2 discovery
├── test_promods_*.py               # ProMods discovery, fuel extraction, companion builder (@local_promods)
├── test_publish_*.py               # Ledger, weekly release orchestration, workflow YAML contracts
├── test_registry_*.py              # Law schemas, contracts, snapshots, timezone resolution
├── test_session_fixtures.py        # Contract & tamper-evidence tests for conftest.py session fixtures
├── test_sii_*.py                   # SII lexer, document, format, hygiene, country, speed limits, boards/locales
├── test_totem_*.py                 # Totem compiler & price formatting
├── test_validate_*.py              # Offline SCS Workshop validator & 1.62 realism invariants
├── test_vfs_*.py                   # CityHash64, HashFS v1/v2, ZIP/dir archives, multi-layer VfsStack
├── test_wheel_packaging.py         # Offline wheel build, clean-room ZIP inventory, isolated CWD CLI smoke
└── test_workflow_summary.py        # GitHub Actions summary/PR/issue renderer & CLI format-summary tests
```

## Test Structure

**Suite Organization:**
- Write 100% function-based tests (`def test_<behavior>(...) -> None:`); do not group tests into `class Test...` containers (0 test classes exist in `tests/`).
- Include `from __future__ import annotations`, full parameter/return type annotations (strict `basedpyright` checks `tests/`), and a module docstring in every test file.
- Use `@pytest.mark.parametrize` for input-matrix and boundary testing (45 usages across `tests/`):
```python
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (b"SiiNunit { }", True),
        (b"\xef\xbb\xbfSiiNunit\r\n{\r\n}\r\n", True),
        (b'SiiNunit\n{\n@include "country/beyond.sui"\n}\n', False),
        (b"3nK\x01\x00\x05\xff\xfe", False),
    ],
)
def test_is_empty_sii_stub(raw: bytes, expected: bool) -> None:
    assert is_empty_sii_stub(raw) is expected
```

**Patterns:**
- **Setup:** Build expensive read-only fixtures once per session in `tests/conftest.py` (`session_baselines`, `session_law_registry`, `session_core_editions`, `session_minimal_workshop_summer`). For tests that mutate Workshop directories or ZIPs, clone into function-scoped `tmp_path` via `clone_workshop(...)` or `rebuild_zip_with_mutations(...)` from `tests/_fixtures.py`.
- **Teardown:** Guard every session-scoped filesystem fixture with SHA-256 anti-mutation checks (`snapshot_edition_integrity`, `snapshot_workshop_integrity`, `assert_editions_unmutated`) executed after `yield` in `tests/conftest.py`. Any accidental in-place mutation fails teardown immediately.
- **Assertions:** Assert exact error codes (`assert "ETS2R-INV-IDENTITY" in _issue_codes(report)`), exact exit codes plus `capsys.readouterr()` output for CLI tests, and deterministic SHA-256 / byte equality for generated artifacts.

## Mocking

**Framework:** `pytest.MonkeyPatch` (`monkeypatch`, used in 26 test files) and `httpx.MockTransport` (used in 7 test files). `unittest.mock` (`MagicMock`, `patch`) is intentionally **not used** anywhere in `tests/` (0 occurrences).

**Patterns:**
- **HTTP transport mocking:** Pass `httpx.MockTransport(handler)` into `create_http_client(transport=...)` and pass `sleep_fn=lambda _: None` to retry helpers (`tests/test_fetch_http.py`, `tests/test_fetch_pipeline.py`, `tests/test_audit_osm_speeds.py`):
```python
def _handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=f"{request.url.host}:{request.url.path}".encode())

allowed = frozenset({"host-a.example", "host-b.example"})
with create_http_client(transport=httpx.MockTransport(_handler)) as client:
    payload = fetch_bytes_with_retry(
        client,
        "https://host-a.example/item/0",
        allowed_hosts=allowed,
        max_retries=0,
        sleep_fn=lambda _: None,
    )
```
- **Environment & path seams:** Use `monkeypatch.setenv(...)`, `monkeypatch.delenv(..., raising=False)`, `monkeypatch.chdir(...)`, and `monkeypatch.setattr(cli_pkg, "resolve_bundled_path", ...)` to isolate filesystem discovery, env vars, and CLI resolution (`tests/test_paths_discovery.py`, `tests/test_promods_discovery.py`, `tests/test_cli_scaffold.py`):
```python
monkeypatch.setenv("ETS2_MOD_DIR", str(env_dir))
assert resolve_mod_dir(explicit) == explicit
assert resolve_mod_dir() == env_dir
monkeypatch.delenv("ETS2_MOD_DIR", raising=False)
```
- **Minimal typed stubs:** Define small local stub classes (`_FakeTraversable` in `tests/test_paths_discovery.py`, `_ChunkedOversizedStream` in `tests/test_fetch_http.py`) instead of untyped mock objects so `basedpyright` strict checks remain satisfied.

**What to Mock:**
- External HTTP endpoints (`httpx.MockTransport`) and retry backoffs (`sleep_fn=lambda _: None`).
- Environment variables (`ETS2_GAME_DIR`, `ETS2_MOD_DIR`, `ETS2_WORKSHOP_DIR`, API keys), current working directory, and OS-specific registry/platform hooks.
- CLI bundled-path resolution seam (`ets2_realism.cli.resolve_bundled_path`) when verifying fallback/error paths.

**What NOT to Mock:**
- VFS archives, SII parsing/patching, law registry validation, package synthesis, or ZIP/Workshop validation — construct real synthetic HashFS v1/v2 archives, deterministic ZIPs, and cloned Workshop trees in `tmp_path`.
- Pydantic schema validation or clean-room license taint scanning.

## Fixtures and Factories

**Test Data:**
- Build synthetic binary archives (`_build_hashfs_v1_simple`, `_build_encrypted_single_zip` in `tests/test_vfs_stack.py`), synthetic ProMods `.scs` ZIPs (`_create_synthetic_promods_eu_def` in `tests/test_wheel_packaging.py`), synthetic XLSX workbooks via `openpyxl` in memory (`tests/test_fetch_pipeline.py`), and synthetic JPEG icons via `PIL.Image` (`tests/test_validate_workshop.py`) directly inside tests rather than checking in binary game fixtures.
- Reuse session-cached read-only builds and clone before mutating (`tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`):
```python
def test_scs_00001_empty_versions_sii(
    session_minimal_workshop_summer: pathlib.Path,
    tmp_path: pathlib.Path,
) -> None:
    ws = clone_workshop(session_minimal_workshop_summer, tmp_path / "ws")
    (ws / "versions.sii").write_bytes(b"SiiNunit\n{\n}\n")
    report = validate_workshop_package(ws)
    assert report.ok is False
    assert "00001" in _issue_codes(report)
```
- Mutate local `.zip` packages deterministically with `rebuild_zip_with_mutations(src_zip, dst_zip, overrides=..., removals=..., extra_entries=...)` (`tests/_fixtures.py`), preserving `(1980, 1, 1, 0, 0, 0)` timestamps.

**Location:**
- Session fixtures: `tests/conftest.py` (`session_baselines`, `session_law_registry`, `session_core_editions`, `session_minimal_workshop_summer`).
- Shared path constants (`REPO_ROOT`, `BASELINE_DIR`, `LAWS_DIR`, `MAPPINGS_PATH`, `ICONS_DIR`, `LOCK_PATH`, `SESSION_PACKAGE_VERSION`) and cloning/integrity helpers: `tests/_fixtures.py`.
- Real read-only repo datasets exercised directly by tests: `data/laws/`, `data/mappings/`, `data/curated/`, `data/baselines/ets2_1.62_def/`, `assets/icons/`, and `state/prices.lock.json`.

## Coverage

**Requirements:**
- Enforced CI minimum: **`>= 85%` line coverage** (`--cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` in `.github/workflows/ci.yml`).
- Line coverage only (`branch = false`, `core = "sysmon"` in `pyproject.toml`); `*/__main__.py` is omitted, and `exclude_also` excludes `if __name__ == "__main__":`, `if TYPE_CHECKING:`, and anchored `...` Protocol stubs (`^\s*\.\.\.\s*$` and `:\s*\.\.\.\s*$`) without excluding executable lines containing `"..."` (verified by `tests/test_cli_scaffold.py::test_pyproject_metadata_and_quality_gates`).
- Keep `--cov` out of `pyproject.toml` `addopts` so ad-hoc single-file test runs stay fast and do not trip `--cov-fail-under`.

**View Coverage:**
```bash
COVERAGE_CORE=sysmon uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail
```

## Test Types

**Unit Tests:**
- Fast, 100% offline tests covering VFS hashing/archives/stack, SII lexer/document/hygiene/patching, Pydantic schemas, timezone/snapshot rules, FX/fuel normalization, HTTP transport limits, and workflow summary rendering.
- Architectural & governance unit tests in `tests/test_cli_scaffold.py`, `tests/test_license_taint_gate.py`, `tests/test_docs_sync.py`, and `tests/test_publish_workflow.py` enforce AST import DAG walls, stdlib-only `paths.py`, zero GPL dependencies in `uv.lock`, SHA-pinned GitHub Actions, zero clean-room taint, and doc-to-CLI parity.

**Integration Tests:**
- Full offline pipeline integration tests in `tests/test_fetch_pipeline.py`, `tests/test_package_builder.py`, `tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`, `tests/test_compose_local.py`, `tests/test_promods_builder.py`, and `tests/test_publish_release.py` exercise end-to-end builds, validation, composition, and release state transitions via real temp files and `ets2_realism.cli.main([...])`.
- Machine-local integration tests gated by markers and `@pytest.mark.skipif(...)`:
  - `local_ets2` (2 tests in `tests/test_baseline_contracts.py`): round-trips against local ETS2 1.62 `version.scs`/`def.scs`/`locale.scs`.
  - `local_promods` (2 tests in `tests/test_compose_local.py` and `tests/test_promods_builder.py`): dry-run and companion build against local ProMods archives.

**E2E / Smoke & Live Canary Tests:**
- Offline standalone wheel E2E smoke test in `tests/test_wheel_packaging.py` builds the `.whl` via `hatchling.build.build_wheel`, audits bundled file inventory/size (`<= 1 MiB`), installs/imports in an isolated external working directory via `subprocess`, and mirrors the 5-command CI smoke matrix in `.github/workflows/ci.yml`.
- Opt-in live network canaries (`tests/test_live_canaries.py`, module-level `pytestmark = pytest.mark.live_network`, 30 tests) verify live upstream FX, EU/global Tier 1, Tier 2 portals, OSM speed rules, and the 90s concurrent dry-run SLA when explicitly invoked online.

## Common Patterns

**Concurrency & Synchronization Testing:**
- No `async`/`await` tests exist (the entire codebase is synchronous).
- Test bounded `ThreadPoolExecutor` concurrency and per-host semaphore limits deterministically using `threading.Lock`, `threading.Barrier`, and `httpx.MockTransport` (`tests/test_fetch_http.py::test_host_limited_transport_caps_same_host_and_allows_distinct_hosts`).

**Error & Negative Testing:**
- Verify exceptions and actionable messages with `pytest.raises(..., match=...)` or inspecting `exc_info.value` (`tests/test_promods_discovery.py`, `tests/test_session_fixtures.py`):
```python
with pytest.raises(FileNotFoundError) as exc_info:
    discover_promods_packs(missing_mod_dir)
message = str(exc_info.value)
assert "ETS2_MOD_DIR" in message
assert "--mod-dir" in message
```
- For CLI error handling, invoke `main([...])` in-process, capture output via `capsys: pytest.CaptureFixture[str]`, assert `exit_code == 1`, and verify diagnostic details on `captured.err` (or structured JSON on `captured.out` when `--json` is passed).
- When testing internal private helpers directly or passing intentionally invalid types to runtime validators under strict `basedpyright`, annotate the exact line with `# pyright: ignore[reportPrivateUsage]` or `# type: ignore[arg-type]` (`tests/test_fetch_http.py`, `tests/test_compose_local.py`).

---

*Testing analysis: 2026-12-13*
