# Stack Research

**Domain:** v2.1 Incremental Capabilities — Python 3.14 `sysmon` Branch Coverage, Steam Web API Smoke Probe, 4-Edition Local ProMods Workshop Sync, and 225/225 Global Coach Audit (`ets2-country-realism`)
**Researched:** 2026-12-26
**Confidence:** HIGH

> **Key Conclusion:** v2.1 requires **zero new PyPI runtime or dev dependencies** and **zero third-party package additions to `uv.lock`**. Every locked C-extension wheel in `uv.lock` (`coverage 7.17.3`, `pydantic-core 2.50.4`, `pillow 13.0.0`) already ships pre-built `cp314` wheels across Linux, Windows, and macOS, and `coverage 7.17.3` natively enables PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` `sysmon` branch coverage on Python 3.14+. All four v2.1 capabilities compose cleanly on the existing MIT/Apache/BSD-permissive stack (`uv.lock` remains 100% GPL-free).

---

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **CPython (Primary Dev & CI)** | `3.14` (`3.14.6` via `uv`) | Primary test, branch-coverage, and build runtime | First CPython release implementing PEP 669 `BRANCH_LEFT` and `BRANCH_RIGHT` monitoring events (finalized after `3.14.0a5`), enabling near-native `sysmon` branch coverage without `ctrace` slowdown. |
| **CPython (Floor Compatibility)** | `3.12` (`requires-python = ">=3.12"`) | Backwards-compatible user install floor & lightweight CI compat job | Preserves standalone `uv tool install` / `pip install` support on existing Python 3.12+ environments while keeping `ruff` (`py312`) and `basedpyright` (`3.12`) enforcing 3.12 syntax/stdlib compatibility. |
| **`uv` + `astral-sh/setup-uv`** | `uv 0.11.31` local / `setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` (`v5.4.2`) | Deterministic lockfile sync, multi-Python provisioning (`3.14` & `3.12`), offline wheel builds | Already SHA-pinned across all 4 workflows; handles `python-version: "3.14"` and `"3.12"` on demand via `uv python install` without adding `actions/setup-python`. |
| **`coverage.py` (via `pytest-cov`)** | `coverage 7.17.3` / `pytest-cov 7.1.0` (already locked) | Fast `sysmon` line + branch coverage (`--cov-branch`, `>= 85%` gate) | Verified directly in locked `coverage 7.17.3` (`coverage/env.py` & `coverage/core.py`): `SYSMON_DEFAULT = CPYTHON and PYVERSION >= (3, 14)` and `PYBEHAVIOR.branch_right_left` natively hooks `BRANCH_LEFT`/`BRANCH_RIGHT` with zero lockfile churn. |
| **`httpx` (existing runtime dep)** | `0.28.1` (already locked) | Read-only Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails/v1/` POST probe | Reuses the project's existing hardened HTTPS client (`fetch/http.py` TLS `verify=True`, exact host allowlist `api.steampowered.com`, bounded reads, `Retry-After`-aware backoff) with zero new dependencies. |
| **Python stdlib `pathlib.Path.is_junction()`** | Stdlib (`>= 3.12`, verified 3.12–3.14) | NTFS directory junction rejection in `publish/_io.py` and `validate/workshop.py` | Introduced in Python 3.12 and unchanged through 3.14; returns `False` safely on POSIX and performs an `O(1)` stat check on Windows. Removing the defensive `getattr(path, "is_junction", None)` fallback also removes an uncoverable branch under `--cov-branch`. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **`pydantic` + `pydantic-core`** | `2.14.3` / `2.50.4` (already locked, `cp314` wheels present) | Strict frozen models for Steam Web API probe receipts, `state/promods_published.local.json` ledger, and 225-territory `CountryLawRecord` schema | All v2.1 structured DTOs (`ConfigDict(strict=True, frozen=True, extra="forbid")`). |
| **`pillow`** | `13.0.0` (already locked, `cp314` wheels present) | Workshop `276x162` `.jpg` preview validation in `validate/workshop.py` | Existing Offline SCS Validator for both `"core"` and `"promods"` profiles. |
| **`hatchling`** | `1.33.0` (already locked) | Offline wheel/sdist builds for `2.1.0` | Rebuilds `ets2_country_realism-2.1.0-py3-none-any.whl` bundling updated 225-territory Coach law JSONs in `_ets2_realism_data`. |
| **Native Valve SteamCMD (`cached_login`)** | OS-installed (`steamcmd.exe` / `steamcmd.sh`) | Zero-cloud-secret local upload for all 4 Workshop editions (Core Summer/Winter + ProMods Summer/Winter `3846827813`/`3846828948`) | Invoked by `publish/local_sync.py` and `scripts/local_workshop_sync.{ps1,cmd}` via existing shredded runscript runner. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| **`ruff` `0.17.5`** | Linting & formatting (`select = ["E", "F", "I", "UP", "B", "SIM", "RUF"]`) | Keep `target-version = "py312"` in `pyproject.toml` even when invoked inside Python 3.14 `.venv` so `UP` rules never rewrite code into 3.13/3.14-only syntax. |
| **`basedpyright` `1.40.2`** | Strict static type checking | Keep `pythonVersion = "3.12"` in `pyproject.toml`. Verified: basedpyright scopes its bundled typeshed to `pythonVersion = "3.12"` regardless of the host Python 3.14 interpreter, catching accidental 3.13/3.14-only stdlib usage while resolving installed 3.14 `.venv` site-packages. |
| **`pytest` `9.2.0` + `pytest-cov` `7.1.0`** | Offline test runner & branch coverage gate | Run with `--cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` on Python 3.14; run **without `--cov`** on the Python 3.12 compatibility job to avoid `ctrace` overhead. |
| **PowerShell 7 / Windows PowerShell (`scripts/local_workshop_sync.{ps1,cmd}`)** | Unattended Windows Task Scheduler launcher | Extend strictly with non-secret ProMods/probe parameters (`ProModsSummerItemId`, `ProModsWinterItemId`, `IncludeProMods`, `ProModsModDir`, `StrictSmokeProbe`) while preserving `$forbiddenKeys` secret rejection. |
| **Clean-room statutory sources (`CC BY 4.0` / Public Domain)** | 169-country non-European M3 Class III touring-coach (`bus`) speed-limit audit | Official national Road Traffic Acts / Highway Codes / Ministry of Transport gazettes, UNECE 1968 Vienna Convention notices, GCC Unified Traffic Law, and WHO *Global Status Report on Road Safety* for cross-verification. Zero scraping libraries needed; validated via existing `ets2-realism audit taint` and `tests/test_coach_speed_limits.py`. |

---

## Installation & Configuration Changes

No new packages are installed. Local upgrade to Python 3.14 and version bump to `2.1.0`:

```bash
# 1. Provision Python 3.14 via uv (downloads cpython-3.14.x standalone)
uv python install 3.14

# 2. Recreate dev .venv on Python 3.14 using the existing frozen lockfile
uv sync --locked --python 3.14

# 3. Verify Python 3.14 sysmon branch coverage locally
COVERAGE_CORE=sysmon uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" \
  --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail

# 4. Verify Python 3.12 runtime compatibility (no coverage overhead)
uv run --python 3.12 --locked --offline pytest -m "not live_network and not local_ets2 and not local_promods"

# 5. After bumping [project].version = "2.1.0" in pyproject.toml, sync self-version in uv.lock offline
uv lock --offline
```

### Exact `pyproject.toml` Delta

```toml
[project]
version = "2.1.0"
requires-python = ">=3.12"  # UNCHANGED

[tool.ruff]
target-version = "py312"    # UNCHANGED (guards 3.12 floor)

[tool.basedpyright]
pythonVersion = "3.12"      # UNCHANGED (guards 3.12 stdlib/syntax floor)

[tool.coverage.run]
source = ["ets2_realism"]
branch = true               # CHANGED from false
# REMOVE hardcoded `core = "sysmon"` here!
# Reason: coverage 7.17.3 auto-selects `sysmon` on CPython 3.14+ via SYSMON_DEFAULT,
# while omitting `core` prevents `CoverageWarning: no-sysmon` if a developer runs
# `pytest --cov` locally on Python 3.12. CI's Python 3.14 `quality` job still pins
# `COVERAGE_CORE: sysmon` explicitly as an env var.
omit = ["*/__main__.py"]
```

### Exact CI Workflow Configuration Changes

1. **`.github/workflows/ci.yml`:**
   - Primary `quality` job:
     - `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` with `enable-cache: true` and `python-version: "3.14"`.
     - Add job-level `env: UV_PYTHON: "3.14"` (or pass `--python 3.14` to `uv sync --locked`) so `uv` deterministically selects Python 3.14 instead of any system Python 3.12 preinstalled on `ubuntu-latest`.
     - Keep `COVERAGE_CORE: sysmon` and add `--cov-branch` to the `pytest` command (`--cov-fail-under=85`).
     - Update isolated wheel smoke test venv from `uv venv "$TMP_SMOKE_DIR/venv" --python 3.12` to `--python 3.14`.
   - New lightweight `compat-py312` job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: contents: read`):
     - `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4` (`persist-credentials: false`).
     - `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` with `enable-cache: true` and `python-version: "3.12"`.
     - `uv sync --locked --python 3.12`.
     - `uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` (no `--cov` flag — fast compatibility verification).
2. **`.github/workflows/phase-a-release.yml`:**
   - Upgrade `python-version: "3.12"` → `"3.14"` (with `UV_PYTHON: "3.14"`) across all 4 jobs for consistency.
   - Close v2.0 advisory item: add `--retry 3 --retry-delay 5 --max-time 60` to both `curl -fsSL` SteamCMD tarball downloads (`publish-workshop-summer` and `publish-workshop-winter`), matching `.github/workflows/workshop-spike.yml`.
3. **`.github/workflows/osm-speed-audit.yml` & `.github/workflows/workshop-spike.yml`:**
   - Upgrade `python-version: "3.12"` → `"3.14"` consistently.
4. **`.gitignore`:**
   - Add `state/promods_published.local.json` (gitignored local ProMods ledger; keeps public `state/published.json` Vanilla-only `schema_version: 1`).

---

## Steam Web API Smoke Probe Contract (`PUB-V2X-01`)

Verified against Valve's `ISteamRemoteStorage/GetPublishedFileDetails/v1/` specification:

- **Endpoint:** `POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`
- **Authentication:** **None required** for public Workshop items (zero Steam Web API key secret).
- **Request Encoding:** `Content-Type: application/x-www-form-urlencoded`
  - Single item: `data={"itemcount": "1", "publishedfileids[0]": str(publishedfileid)}`
  - Multi-item batch (supported natively when probing multiple uploaded editions): `itemcount=N`, `publishedfileids[0..N-1]`.
- **Response JSON Schema (key fields):**
  ```json
  {
    "response": {
      "result": 1,
      "resultcount": 1,
      "publishedfiledetails": [
        {
          "publishedfileid": "3846827813",
          "result": 1,
          "consumer_app_id": 227300,
          "time_created": 1700000000,
          "time_updated": 1798280000,
          "visibility": 0,
          "file_size": "123456"
        }
      ]
    }
  }
  ```
- **Critical Parsing & Edge-Case Rules:**
  1. `publishedfileid` is returned as a **string** (`"3846827813"`), whereas `response.result`, item `result`, and `time_updated` are **integers** (`int`). Strict Pydantic models must validate `publishedfileid: str` (or coerce/match `str(expected_id)`) rather than assuming `int`.
  2. Check **both** `response.result == 1` and item `result == 1` (`k_EResultOK`).
  3. Hidden/private/friends-only items (e.g. `workshop-sandbox` `visibility: 2`) return item `result == 9` (`k_EResultFileNotFound` / restricted) to unauthenticated queries — classify distinctly as `"private_or_not_found"` so warn-by-default handles sandbox/hidden items gracefully instead of misreporting a Steam outage.
  4. **Propagation & Retry Budget:** Valve's Web API can lag several seconds behind `workshop_build_item` commit and aggressively rate-limits (`HTTP 429`). Capture pre-upload `time_updated` (best-effort) or upload-start UTC epoch floor, then poll post-upload with **bounded attempts** (e.g., 3–4 attempts with stepped backoff `3s, 6s, 12s`), respecting `Retry-After` on `429` and retrying `500/502/503/504`/network timeouts, capped at `<= 15s` per request and `<= 1 MiB` response body.
  5. **Warn-by-default vs `--strict-smoke-probe`:** Never fail an already-verified 5-part SteamCMD receipt on transient Steam Web API outage unless `--strict-smoke-probe` is explicitly passed.

---

## Critical Architectural & AST DAG Integration Points

Inspecting `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls`) and `src/ets2_realism/publish/vdf.py` reveals **three concrete integration constraints** for v2.1:

1. **`publish/` AST DAG wall forbids `httpx`, `fetch`, and `merge`:**
   - `tests/test_cli_scaffold.py` enforces `online_third_party = {"httpx", "openpyxl"}` and `wall_specs["publish"] = {"fetch", "merge", "audit"}`.
   - **Steam Web API Probe placement:** Put the `httpx`-based `GetPublishedFileDetails` client in `src/ets2_realism/fetch/steam_api.py` (reusing `fetch/http.py` allowlist/TLS/retry primitives) and inject a narrow `Protocol` / callable (`WorkshopSmokeProbeFn`) from `src/ets2_realism/cli/publish_cmd.py` into `publish/local_sync.py` (and `publish/steamcmd.py` if exposed via `steamcmd-run`).
   - **ProMods Builder wiring:** `promods_builder.py` lives in `src/ets2_realism/merge/promods_builder.py` (not a separate `promods/` subpackage). Inject a `ProModsBuilderFn` callable from `src/ets2_realism/cli/publish_cmd.py` into `publish/local_sync.py` so `publish/` never imports `merge/` directly.
   - **Result:** All 7 offline AST DAG isolation walls remain 100% intact with zero wall relaxation and deterministic offline unit-test injection.
2. **`publish/vdf.py::prepare_steamcmd_upload()` currently hardcodes `profile="core"`:**
   - Line 459 calls `validate_workshop_package(resolved_contentfolder, baseline_dir=resolved_baseline_dir, profile="core")`.
   - Extend signature with `profile: PackageProfile = "core"` so ProMods uploads validate with `profile="promods"` (`validate/models.py` already supports `Literal["core", "promods", "combo"]`).
3. **2.1.0 Advisory Cleanups (zero new deps):**
   - `publish/_io.py::is_dir_junction()` and `validate/workshop.py::_is_dir_junction()`: replace `getattr(path, "is_junction", None)` with direct `return path.is_junction()` (guaranteed on Python `>= 3.12`, removes uncoverable branch under `--cov-branch`).
   - `publish/vdf.py::_MD_ITALIC_ASTERISK_RE`: add `\\` to the trailing negative lookahead (`(?![\w/\\*])`) and guard glob-like wildcards (`*.scs`, `*.sui`) using stdlib `re`.

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| **`fetch/steam_api.py` (`httpx`) + callable DI into `publish/`** | Stdlib `urllib.request` inside `publish/` | Only if `fetch/` were removed; `urllib.request` duplicates TLS/redirect/retry/bounded-read logic already hardened in `fetch/http.py`. |
| **Omit `core = "sysmon"` in `pyproject.toml`, set `COVERAGE_CORE: sysmon` in Python 3.14 CI** | Hardcode `core = "sysmon"` + `disable_warnings = ["no-sysmon"]` in `pyproject.toml` | Acceptable fallback if you want Python 3.12 local line-only runs to stay on `sysmon`, but with `branch = true`, Python 3.12 always falls back to `ctrace` anyway — omitting `core` lets `coverage 7.17.3` auto-select `sysmon` on 3.14+ cleanly. |
| **Keep `setup-uv@v5` SHA (`d4b2f3b6...`)** | Bump to newer `setup-uv` v6/v7 SHA | Only if GitHub Actions deprecates the Node runtime used by `setup-uv@v5`; `v5.4.2` already delegates Python 3.14 provisioning to `uv` with zero issues. |
| **Separate `compat-py312` job (no `--cov`) + primary Python 3.14 `quality` job (`--cov-branch`)** | Matrix `[3.12, 3.14]` running `--cov-branch` on both | Never worth it: running `--cov-branch` on Python 3.12 falls back to `ctrace`, slowing the suite substantially while duplicating the exact coverage report already measured at near-native speed on 3.14. |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **Third-party Steam Python SDKs (`steam`, `python-valve`, `steamwebapi`)** | Unnecessary PyPI dependencies, unmaintained wrappers, potential transitive license/security risk for a single 15-line `POST` form call. | Existing `httpx 0.28.1` + `fetch/http.py` calling `ISteamRemoteStorage/GetPublishedFileDetails/v1/` directly. |
| **`actions/setup-python` alongside `astral-sh/setup-uv`** | Redundant action pin and dual Python toolchain path; `setup-uv` already provisions `3.14` and `3.12` directly via `uv`. | `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` with `python-version` + `UV_PYTHON`. |
| **`--cov-branch` on Python 3.12** | CPython 3.12 lacks PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT`; `coverage.py` warns (`no-sysmon`) and falls back to slow `ctrace`. | Run `--cov-branch` exclusively on Python 3.14 (`sysmon`); run Python 3.12 CI job without `--cov`. |
| **Bumping `requires-python` to `>=3.14` or `ruff`/`basedpyright` target to `3.14`** | Breaks standalone installs for Python 3.12/3.13 users and permits 3.13/3.14-only stdlib/syntax regressions. | Keep `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"`. |
| **Storing ProMods state inside tracked `state/published.json`** | Breaks locked Vanilla-only `schema_version: 1` contract and leaks local-only ProMods build hashes into public Git history. | Separate gitignored `state/promods_published.local.json` reusing `PublishedLedger` (`schema_version: 1`). |
| **OSM / Wikipedia / `GlobalPetrolPrices` / `MyLPG` / `IEA` data for 169-country Coach audit** | Violates `CC BY 4.0` clean-room provenance (`CC BY-SA` / `ODbL` / `CC BY-NC-ND` taint) and trips `ETS2R-INV-LICENSE-TAINT`. | Primary national road traffic statutes, official Ministry of Transport gazettes, UNECE 1968 Convention, and WHO safety reference tables. |
| **GPL / LGPL / AGPL dependencies (`py7zr` extras, etc.)** | Fails automated 3-header `uv.lock` copyleft gate (`test_zero_gpl_dependencies_in_lockfile_and_metadata`). | Zero new PyPI deps (`uv.lock` stays 100% permissive). |

---

## Stack Patterns by Variant

**Primary CI (`quality` job, Python 3.14):**
- `python-version: "3.14"`, `UV_PYTHON: "3.14"`, `COVERAGE_CORE: sysmon`, `pytest --cov=ets2_realism --cov-branch --cov-fail-under=85`, plus `ruff`, `basedpyright`, `audit taint`, and offline wheel smoke test on Python 3.14.
- Because `coverage 7.17.3` uses PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` natively on 3.14, combined line+branch coverage runs at near-native speed.

**Compatibility CI (`compat-py312` job, Python 3.12):**
- `python-version: "3.12"`, `UV_PYTHON: "3.12"`, `uv sync --locked --python 3.12`, offline `pytest` **without `--cov`**.
- Because `requires-python = ">=3.12"` remains our public contract, this catches any 3.12 runtime regression missed by static `py312` checks without paying `ctrace` cost.

**Local Workshop Sync (`ets2-realism publish local-sync`):**
- Core-only (default): uses existing `state/published.json` + Phase A bundle + `profile="core"`.
- 4-Edition (`--include-promods`): reuses `snapshots-latest` / bundle snapshots + local ProMods archives via injected `merge.promods_builder`, validates with `profile="promods"`, diff-gates against gitignored `state/promods_published.local.json`, uploads `3846827813` (Summer) & `3846828948` (Winter) via native `cached_login`, and runs read-only Steam Web API smoke probe (warn-by-default, `--strict-smoke-probe` for hard-fail).

---

## Version Compatibility

| Package / Runtime | Compatible With | Notes |
|-------------------|-----------------|-------|
| `coverage 7.17.3` (locked) | Python `3.12`, `3.13`, `3.14`, `3.14t`, `3.15` | Pre-built wheels for all platforms already in `uv.lock`. `sysmon` branch coverage activates natively on Python `> 3.14.0a5` (`SYSMON_DEFAULT = True` on `>= 3.14`). |
| `pytest-cov 7.1.0` + `pytest 9.2.0` (locked) | Python `3.12`–`3.14`, `coverage 7.17.3` | Pure Python wheels; `--cov-branch` forwards `branch=True` cleanly to `coverage 7.17.3`. |
| `pydantic 2.14.3` + `pydantic-core 2.50.4` (locked) | Python `3.12`–`3.15` | `cp312`, `cp313`, `cp314`, `cp314t`, `cp315` wheels already present in `uv.lock`. |
| `pillow 13.0.0` (locked) | Python `3.12`–`3.15` | `cp312`, `cp313`, `cp314`, `cp314t`, `cp315` wheels already present in `uv.lock`. |
| `httpx 0.28.1` + `httpcore 1.0.9` + `anyio 4.16.0` (locked) | Python `3.12`–`3.14` | Pure Python wheels (`py3-none-any`). |
| `ruff 0.17.5` & `basedpyright 1.40.2` (locked) | Running on Python `3.14`, targeting `py312` / `"3.12"` | Verified: static target version overrides host runtime version for syntax & stdlib typeshed enforcement. |
| `astral-sh/setup-uv` `v5.4.2` (`d4b2f3b6...`) | Python `3.12` & `3.14` | Delegates Python installation to `uv`; pair with `UV_PYTHON` env or `--python` flag for deterministic venv binding. |

---

## Sources

- **Repository lockfile & installed `coverage 7.17.3` source inspection (HIGH confidence):** `uv.lock` (verified `cp314` wheels for `coverage 7.17.3`, `pydantic-core 2.50.4`, `pillow 13.0.0`), `.venv/Lib/site-packages/coverage/{core,env,sysmon}.py` (verified `SYSMON_DEFAULT = CPYTHON and PYVERSION >= (3, 14)`, `PYBEHAVIOR.branch_right_left`, `events.BRANCH_LEFT`/`BRANCH_RIGHT`, and `no-sysmon` warning on `< 3.14`), `tests/test_cli_scaffold.py` (verified AST DAG walls and 3-header GPL gate), `src/ets2_realism/publish/{_io,vdf,local_sync,steamcmd}.py`.
- **Coverage.py & PEP 669 official docs (HIGH confidence):** `coverage.readthedocs.io` & Ned Batchelder release notes confirming `sysmon` default on Python 3.14 (`>= 7.10`) and `BRANCH_LEFT`/`BRANCH_RIGHT` support in Python 3.14 (`> 3.14.0a5`).
- **Python 3.12–3.14 official stdlib documentation (HIGH confidence):** `docs.python.org` confirming `os.path.isjunction()` and `pathlib.Path.is_junction()` added in Python 3.12 and stable through Python 3.14 (always `False` on POSIX).
- **Steamworks Web API `ISteamRemoteStorage/GetPublishedFileDetails/v1/` documentation (HIGH confidence):** `partner.steamgames.com` / Steam Web API reference confirming unauthenticated `POST` with `application/x-www-form-urlencoded` (`itemcount`, `publishedfileids[0]`), string `publishedfileid`, integer `result` (`1` OK, `9` missing/private) & `time_updated` Unix epoch seconds, and HTTP `429` rate-limiting behavior.
- **Astral `uv` / `setup-uv` & `basedpyright` documentation (HIGH confidence):** Confirmed `uv python list 3.14` (`cpython-3.14.6` available locally), `setup-uv@v5.4.2` (`d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86`) + `UV_PYTHON` binding, and `basedpyright` `pythonVersion = "3.12"` typeshed scoping when run inside a Python 3.14 venv.

---
*Stack research for: ETS2 Country Realism v2.1*
*Researched: 2026-12-26*
