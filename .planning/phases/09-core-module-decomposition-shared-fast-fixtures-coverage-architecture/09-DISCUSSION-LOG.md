# Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-02
**Phase:** 09-Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture
**Areas discussed:** Validator single-pass scope & `merge/compose.py` stage layout (`ARCH-01`); CLI package monkeypatch seams & `_common.py` arg helpers (`ARCH-02`); Scaffold test modernization & `uv.lock` GPL-free gate scope (`ARCH-03`); Shared `conftest.py` fixture migration breadth & `sysmon` coverage baseline (`ARCH-04`)

---

## Gray Area Selection

| Option | Description | Selected |
|--------|-------------|----------|
| 1. Validator single-pass scope & `merge/compose.py` stage layout (`ARCH-01`) | Unifying single-pass `SiiDocument.parse()` across `_contents.py`/`_manifest.py`/`versions.sii`, `doc is None` short-circuiting, and single-file vs submodule stage organization in `merge/compose.py` | ✓ |
| 2. CLI package monkeypatch seams & `_common.py` arg helpers (`ARCH-02`) | Minimal vs broad re-export surface on `cli/__init__.py` (covering live-verified `run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`), `_common.py` deduplication, and keeping Phase 10 `format-summary` out of Phase 9 | ✓ |
| 3. Scaffold test modernization & `uv.lock` GPL-free gate scope (`ARCH-03`) | Runtime+dev vs runtime-only GPL-free audit, empty-metadata enforcement, OS-marker skipping (`colorama`), and Phase 9 vs Phase 10 `ci.yml` boundary | ✓ |
| 4. Shared `conftest.py` fixture migration breadth & `sysmon` coverage baseline (`ARCH-04`) | Full 8-module vs 5-module migration, 76-file `session_minimal_workshop_summer` clone, and keeping default `pytest` `addopts` un-instrumented while recording a `sysmon` baseline | ✓ |

**User's choice:** Discuss all 4 areas across 2 focused question rounds.

---

## Round 1: `ARCH-01` & `ARCH-02`

### Question 1: `[ARCH-01]` How broadly should single-pass SII parsing apply across `validate/`?

| Option | Description | Selected |
|--------|-------------|----------|
| Unify across `_contents.py`, `_manifest.py`, and `versions.sii`; skip domain parsers when `doc is None` (Recommended) | Clean 1-scan guarantee across every SII file in the validator; avoids redundant `"00008"` noise on `3nK`/binary/invalid-UTF-8 rejects | ✓ |
| Single-pass in `_contents.py` only | Keep `_manifest.py` and `versions.sii` calling `validate_sii_hygiene()` + `SiiDocument.parse()` separately | |
| Single-pass everywhere, still call domain parsers on `raw` when `doc is None` | Preserves dual `"00004"`+`"00008"` errors on binary/encoding rejects | |

**User's choice:** Unify single-pass `SiiDocument.parse()` across `_contents.py`, `_manifest.py`, and `versions.sii`; skip domain parsers when `doc is None`.

### Question 2: `[ARCH-01]` How should the 5 stages of `merge/compose.py` be organized?

| Option | Description | Selected |
|--------|-------------|----------|
| Private typed stage functions + frozen dataclasses inside `merge/compose.py` (Recommended) | Matches Phase 8 `fetch/pipeline.py`; zero new files in `merge/` | ✓ |
| Split stages into separate private submodules (`merge/_compose_*.py`) | Separate helper files re-exported by `merge/compose.py` | |

**User's choice:** Private typed stage functions + frozen dataclasses inside `merge/compose.py`.

### Question 3: `[ARCH-02]` How should `src/ets2_realism/cli/__init__.py` preserve monkeypatch seams and structure `_common.py`?

| Option | Description | Selected |
|--------|-------------|----------|
| Minimal `cli/__init__.py` (`main`, `build_parser`, `CommandHandler` + 3 tested seams: `run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`) + shared arg helpers in `_common.py`; keep Phase 10 `format-summary` out of Phase 9 (Recommended) | Zero test breakage, clean narrow facade, crisp Phase 9/10 boundary | ✓ |
| Broad `cli/__init__.py` facade re-exporting all domain functions called by handlers | Larger facade surface than needed | |
| Strict `cli/__init__.py` (`main`/`build_parser` only) and migrate tests to patch submodules | Breaks existing monkeypatch seams in `tests/` | |

**User's choice:** Minimal `cli/__init__.py` (`main`, `build_parser`, `CommandHandler` + 3 tested seams) + shared arg helpers in `_common.py`; keep Phase 10 `format-summary` out of Phase 9.

---

## Round 2: `ARCH-03` & `ARCH-04`

### Question 4: `[ARCH-03]` How strict should the automated `uv.lock` GPL-free dependency gate be?

| Option | Description | Selected |
|--------|-------------|----------|
| Audit ALL installed `uv.lock` packages (runtime + dev) across `License-Expression`, `License`, and `Classifier`; fail on GPL/AGPL/LGPL or empty license metadata; skip OS-marker deps absent on current OS while requiring all runtime deps to be installed and audited (Recommended) | Catches copyleft or unlabeled dependencies across the entire dev+runtime supply chain without false failures on Linux for Windows-only `colorama` | ✓ |
| Audit runtime transitive dependencies only | Ignores dev tools (`ruff`, `basedpyright`, `pytest`, `hatchling`) | |
| Blocklist-only on all installed `uv.lock` packages | Allows packages with empty license metadata to slip through | |

**User's choice:** Audit ALL installed `uv.lock` packages (runtime + dev) across `License-Expression`, `License`, and `Classifier`; fail on GPL/AGPL/LGPL or empty license metadata; skip OS-marker deps absent on current OS while requiring all runtime deps to be installed and audited.

### Question 5: `[ARCH-03]` How should `test_cli_scaffold.py` handle the Phase 9 vs Phase 10 CI workflow boundary?

| Option | Description | Selected |
|--------|-------------|----------|
| Modernize version/layout/dependency-pin/AST-wall tests + GPL-free gate now; keep `test_ci_workflow_configuration()` matching current `ci.yml` until Phase 10 updates `ci.yml` in lockstep (Recommended) | Clean phase separation; no premature relaxation of workflow checks before Phase 10 SHA pinning | ✓ |
| Relax `test_ci_workflow_configuration()` now ahead of Phase 10 | Touches workflow assertions across two phases | |

**User's choice:** Modernize version/layout/dependency-pin/AST-wall tests + GPL-free gate now; keep `test_ci_workflow_configuration()` matching current `ci.yml` until Phase 10 updates `ci.yml` in lockstep.

### Question 6: `[ARCH-04]` How broadly should Phase 9 migrate heavy test modules to `tests/conftest.py` and configure `sysmon` coverage?

| Option | Description | Selected |
|--------|-------------|----------|
| Full 8-module migration + `session_minimal_workshop_summer` (76-file clone with SHA-256 guard) + `[tool.coverage.*]` `sysmon` config (keep default `pytest` `addopts` un-instrumented, record measured baseline coverage in Phase 9 verification) (Recommended) | Maximum test-suite speedup with anti-mutation safety and exact baseline coverage for Phase 10 | ✓ |
| Core 5-module migration only + `[tool.coverage.*]` `sysmon` config | Leaves `test_publish_release`, `test_promods_builder`, and `test_compose_local` unoptimized | |
| Full 8-module migration without `session_minimal_workshop_summer` | Keeps cloning/parsing all 579 files on ~55+ `baseline_dir=None` negative SCS tests | |

**User's choice:** Full 8-module migration + `session_minimal_workshop_summer` (76-file clone with SHA-256 guard) + `[tool.coverage.*]` `sysmon` config (keep default `pytest` `addopts` un-instrumented, record measured baseline coverage in Phase 9 verification).
