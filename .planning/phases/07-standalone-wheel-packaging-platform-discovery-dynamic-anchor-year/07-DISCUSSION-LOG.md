# Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-01
**Phase:** 07-Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`
**Areas discussed:** Repo-vs-wheel resolution & `prices.lock.json` / write-path boundaries (`PKG-01`); Workstation path removal (`D:\`) & custom `-homedir` / `local_promods` ergonomics (`PKG-03`); Dynamic `--anchor-year` conflict handling & validation (`PKG-04`); Phase 7 lockstep contract tests & offline wheel smoke scope (`PKG-02`)

---

## Gray Area Selection

| Option | Description | Selected |
|--------|-------------|----------|
| 1. Repo-vs-wheel resolution & `prices.lock.json` / write-path boundaries | `find_repo_root()` probe order when an installed wheel runs inside a repo checkout, and exact read-only fallback vs CWD-relative rules for `prices.lock.json` | ✓ |
| 2. Workstation path removal (`D:\`) & custom `-homedir` / `local_promods` ergonomics | Removing `DEFAULT_ETS2_GAME_DIR` / `D:\ETS2Data`, OS-standard + Proton discovery vs Steam `-homedir` probing, and `@pytest.mark.local_promods` discovery | ✓ |
| 3. Dynamic `--anchor-year` conflict handling (`--snapshot` / `--date`) & validation | Handling `--snapshot` + `--anchor-year` together and year-range validation once `DEFAULT_ANCHOR_YEAR = 2026` is removed | ✓ |
| 4. Phase 7 lockstep contract tests & offline wheel smoke scope | Scope of Phase 7 updates to `tests/test_cli_scaffold.py` vs Phase 9 `ARCH-03`, and breadth of offline wheel smoke tests in `tests/test_wheel_packaging.py` | ✓ |

**User's choice:** Discuss all 4 areas across 2 focused question rounds.

---

## Area 1: Repo-vs-Wheel Resolution & `prices.lock.json` / Write-Path Boundaries (`PKG-01`)

### Question 1: How should `find_repo_root()` resolve read-only data when an installed wheel is run from inside a repo checkout?

| Option | Description | Selected |
|--------|-------------|----------|
| Probe CWD first, then `__file__` (Recommended) | Editable installs always find the repo; wheels use `_ets2_realism_data` externally and pick up live repo `data/` if run inside a checkout | ✓ |
| Probe `__file__` only | Editable installs use repo `data/`, while non-editable wheels always use their own bundled `_ets2_realism_data` regardless of CWD | |

**User's choice:** Probe CWD first, then `__file__`.

### Question 2: Which commands should fall back to the wheel's read-only `state/prices.lock.json` when `--prices-lock` is omitted?

| Option | Description | Selected |
|--------|-------------|----------|
| Bundled fallback on `package build`, `package promods`, `compose-local`, and `publish release`; keep `registry snapshot --prices-lock=None` as 36-country Vanilla-only and `fetch --lock-path` strictly CWD-relative (Recommended) | Preserves `registry snapshot` Vanilla-only default and prevents `fetch` from reading/writing `site-packages` | ✓ |
| Also resolve `registry snapshot --prices-lock` to bundled `state/prices.lock.json` by default (adding `--no-prices-lock` for Vanilla-only) | Changes `registry snapshot` default to 225 territories unless opted out | |

**User's choice:** Bundled fallback on `package build`, `package promods`, `compose-local`, and `publish release`; keep `registry snapshot --prices-lock=None` as 36-country Vanilla-only and `fetch --lock-path` strictly CWD-relative.

---

## Area 2: Workstation Path Removal (`D:\`) & Custom `-homedir` / `local_promods` Ergonomics (`PKG-03`)

### Question 3: How should `DEFAULT_ETS2_GAME_DIR` and custom Windows `-homedir` paths (like `D:\ETS2Data`) be handled?

| Option | Description | Selected |
|--------|-------------|----------|
| Remove `DEFAULT_ETS2_GAME_DIR` completely and keep `resolve_mod_dir()` strictly OS-standard + Proton (with an actionable `ETS2_MOD_DIR` / `--mod-dir` hint when missing) (Recommended) | Zero workstation leakage and zero Steam user `localconfig.vdf` parsing | ✓ |
| Keep `DEFAULT_ETS2_GAME_DIR` as a canonical platform fallback (no `D:\`) and keep `resolve_mod_dir()` strictly OS-standard + Proton | Retains deprecated constant alias | |
| Remove `DEFAULT_ETS2_GAME_DIR` and also probe Steam `localconfig.vdf` for custom `-homedir` launch options | Auto-discovers custom `-homedir` by reading Steam user account config files | |

**User's choice:** Remove `DEFAULT_ETS2_GAME_DIR` completely and keep `resolve_mod_dir()` strictly OS-standard + Proton (with an actionable `ETS2_MOD_DIR` / `--mod-dir` hint when missing).

### Question 4: How should `@pytest.mark.local_promods` tests locate local ETS2 data / mod directories once `D:\` defaults are removed from `src/`?

| Option | Description | Selected |
|--------|-------------|----------|
| Resolve via `ETS2_MOD_DIR` / `resolve_mod_dir()` (deriving ETS2 data dir as `mod_dir.parent`) and `pytest.skip` when absent (Recommended) | Zero hardcoded `D:\` paths in `src/` or `tests/` | ✓ |
| Purge all `D:\` paths from `src/`, but keep `D:\ETS2Data` as a test-only fallback inside `@pytest.mark.local_promods` tests | Avoids needing `ETS2_MOD_DIR` locally on maintainer workstation | |

**User's choice:** Resolve via `ETS2_MOD_DIR` / `resolve_mod_dir()` (deriving ETS2 data dir as `mod_dir.parent`) and `pytest.skip` when absent.

---

## Area 3: Dynamic `--anchor-year` Conflict Handling & Validation (`PKG-04`)

### Question 5: What should happen if a user passes both `--snapshot` and `--anchor-year` to `package promods` or `compose-local`?

| Option | Description | Selected |
|--------|-------------|----------|
| Reject with a clear CLI error (mutually exclusive) (Recommended) | `--snapshot` already bakes seasonal DST offsets, so failing fast avoids silent confusion | ✓ |
| Warn on stderr and ignore `--anchor-year` | Use the snapshot's baked `anchor_date` with a warning | |
| Silently ignore `--anchor-year` when `--snapshot` is supplied | Match existing `--prices-lock` behavior when `--snapshot` is supplied | |

**User's choice:** Reject with a clear CLI error (mutually exclusive).

### Question 6: What validation bounds should apply to `anchor_year` once `DEFAULT_ANCHOR_YEAR = 2026` is removed?

| Option | Description | Selected |
|--------|-------------|----------|
| Remove `DEFAULT_ANCHOR_YEAR` completely, validate `1970 <= anchor_year <= 2100` (`ValueError` / CLI exit 1 outside range), and keep `--date` overriding `--anchor-year` on `registry snapshot` & `package build` (Recommended) | Prevents nonsensical dates while preserving `--date` precedence | ✓ |
| Remove `DEFAULT_ANCHOR_YEAR` completely and allow any Python date year (`1..9999`) without extra bounds | Minimal validation only | |

**User's choice:** Remove `DEFAULT_ANCHOR_YEAR` completely, validate `1970 <= anchor_year <= 2100` (`ValueError` / CLI exit 1 outside range), and keep `--date` overriding `--anchor-year` on `registry snapshot` & `package build`.

---

## Area 4: Phase 7 Lockstep Contract Tests & Offline Wheel Smoke Scope (`PKG-02`)

### Question 7: How much of `tests/test_cli_scaffold.py` should Phase 7 update?

| Option | Description | Selected |
|--------|-------------|----------|
| Minimal targeted lockstep now (dynamic version == `pyproject.toml` `1.1.0` + `importlib.metadata`, allow `paths.py` + enforce stdlib-only leaf AST wall on `paths.py`, add `hatchling` in dev/`uv.lock`) and defer broader `ARCH-03` refactor + GPL gate to Phase 9 (Recommended) | Keeps Phase 7 focused and immediately enforces the `paths.py` leaf invariant | ✓ |
| Pull the full `ARCH-03` `test_cli_scaffold.py` modernization and GPL lockfile gate forward into Phase 7 | Expands Phase 7 scope into Phase 9 | |

**User's choice:** Minimal targeted lockstep now; defer broader `ARCH-03` refactor + GPL gate to Phase 9.

### Question 8: How thorough should the offline wheel smoke test in `tests/test_wheel_packaging.py` be?

| Option | Description | Selected |
|--------|-------------|----------|
| Full offline matrix: wheel ZIP integrity (`< 1 MiB`, 240 files under `_ets2_realism_data/`, zero `.sii`/`.sui`/`.scs`, zero shadowing) + isolated external-CWD subprocess smoke for `--version`, `registry validate`, `package build`, `validate local`, synthetic `package promods`, and `compose-local --dry-run` (Recommended) | Proves every core CLI workflow end-to-end from an isolated wheel install outside the repo | ✓ |
| Lightweight smoke: wheel ZIP integrity + external-CWD subprocess for `--version`, `registry validate`, and `compose-local --dry-run` only | Faster test, omits `package build` / `validate local` / `package promods` | |

**User's choice:** Full offline matrix covering wheel ZIP integrity, editable parity, and isolated external-CWD subprocess smoke across all 6 CLI workflows.
