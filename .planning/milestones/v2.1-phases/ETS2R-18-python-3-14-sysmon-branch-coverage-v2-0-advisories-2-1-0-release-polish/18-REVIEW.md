---
phase: ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
reviewed: 2026-12-29T13:51:53Z
depth: deep
files_reviewed: 25
files_reviewed_list:
  - .github/workflows/ci.yml
  - .github/workflows/osm-speed-audit.yml
  - .github/workflows/phase-a-release.yml
  - .github/workflows/workshop-spike.yml
  - CONTRIBUTING.md
  - README.md
  - docs/ARCHITECTURE.md
  - docs/CLI_REFERENCE.md
  - docs/USER_GUIDE.md
  - pyproject.toml
  - src/ets2_realism/__init__.py
  - src/ets2_realism/publish/_io.py
  - src/ets2_realism/publish/vdf.py
  - src/ets2_realism/validate/workshop.py
  - src/ets2_realism/vfs/dir_archive.py
  - tests/test_cli_scaffold.py
  - tests/test_docs_sync.py
  - tests/test_paths_discovery.py
  - tests/test_publish_local_sync.py
  - tests/test_publish_promods_sync.py
  - tests/test_publish_smoke_probe.py
  - tests/test_publish_vdf.py
  - tests/test_publish_workflow.py
  - tests/test_validate_workshop.py
  - tests/test_wheel_packaging.py
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
  necessity: 1
status: issues_found
---

# Phase ETS2R-18: Code Review Report

**Reviewed:** 2026-12-29T13:51:53Z
**Depth:** deep
**Files Reviewed:** 25 (plus `uv.lock` verified for lockfile consistency and Python 3.12/3.14 wheel coverage)
**Status:** issues_found

## Summary

Deep adversarial review of all source, workflow, packaging, documentation, and test files changed across `94e3a61..HEAD` in Phase ETS2R-18 (Python 3.14 `sysmon` branch coverage rollout, `compat-py312` guard job, v2.0 advisory closures, Phase 17 review-fix regressions, and the 2.1.0 release bump + documentation sync).

**Verified clean areas:**
- **Zero Critical / Security / Supply-Chain defects:** All four GitHub Actions workflows pin every third-party action to immutable 40-character commit SHAs, enforce job-level `timeout-minutes`, preserve `persist-credentials: false` on read-only checkouts, avoid `${{ ... }}` interpolation in `run:` blocks and inline Python heredocs, and apply bounded retries (`curl -fsSL --retry 3 --retry-delay 5 --max-time 60`) on all SteamCMD downloads (`phase-a-release.yml` Summer & Winter jobs and `workshop-spike.yml`).
- **AST DAG isolation & clean-room invariants:** All subpackage import walls, stdlib-only `paths.py` leaf enforcement, `cli/audit_cmd.py` quarantine, and GPL-free `uv.lock` checks remain intact (`ruff check`, `ruff format --check`, and `basedpyright` strict pass with 0 errors/warnings).
- **Python 3.12 compatibility & `uv.lock` integrity:** `uv lock --check --offline` exits 0 with zero drift, every binary wheel in `uv.lock` provides both `cp312` and `cp314` (or `abi3`) wheels, `pyproject.toml` locks `requires-python = ">=3.12"`, `target-version = "py312"`, `pythonVersion = "3.12"`, and omits hardcoded `core = "sysmon"` while enabling `branch = true`, and all workflows pin Python `3.14` cleanly except `ci.yml`'s dedicated `compat-py312` job.
- **ReDoS safety:** `_MD_ITALIC_ASTERISK_RE` excludes `*` from `[^*\n]+?` and executes in strictly linear O(N) time (<0.5 ms on 25,000-character adversarial inputs).

**Concerns surfaced (0 Critical, 2 Warnings, 3 Info including 1 Necessity):**
1. `_MD_ITALIC_ASTERISK_RE` still strips asterisks from hyphen-bounded wildcard globs (`promods-*-v285.scs and promods-*-v286.scs` -> `promods--v285.scs and promods--v286.scs`) because `-` is missing from its outer lookbehind/lookahead guards (`WR-01`).
2. `docs/ARCHITECTURE.md:216` documents a non-existent function name (`probe_workshop_item_updated`) instead of `query_published_file_details` / `run_post_upload_smoke_probe` (`WR-02`).
3. Three low-severity / informational items: lapsed Python <3.12 private `_is_dir_junction` 1-line wrappers (`IN-01`, necessity), unconditional `line.replace("**", "")` stripping recursive globstars (`IN-02`), and duplicated 27-line wheel smoke bash blocks in `ci.yml` (`IN-03`).

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: `_MD_ITALIC_ASTERISK_RE` corrupts hyphen-bounded wildcard globs in changenotes

**Classification:** WARNING
**File:** `src/ets2_realism/publish/vdf.py:43-45`
**Issue:** `_MD_ITALIC_ASTERISK_RE` (`r"(?<![\w/\\*])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*]|\.\w)"`) guards against word characters (`\w`), slashes (`/`, `\`), repeated `*`, and dot-extension globs (`*.sii`), but omits `-` from the outer lookbehind `(?<![\w/\\*])` and lookahead `(?![\w/\\*]|\.\w)`. Because `-` is the primary filename delimiter in ProMods and ETS2 archives (e.g., `promods-*-v285.scs`, `promods-*-defmap`, `(*-summer)`), any changenote line containing two hyphen-delimited wildcards silently corrupts both globs:
- `Updated promods-*-v285.scs and promods-*-v286.scs` -> `Updated promods--v285.scs and promods--v286.scs`
- `Updated (*-summer) and (*-winter)` -> `Updated (-summer) and (-winter)`

**Fix:** Include `-` in the outer identifier/delimiter lookbehind and lookahead (which preserves valid space-delimited italics such as `*--dry-run*`, `*-5%*`, `*Summer* - *Winter*`, and `*foo-bar*` while protecting hyphenated wildcards):
```python
_MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![\w/\\*-])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*-]|\.\w)"
)
```
Add regression cases for `promods-*-v285.scs and promods-*-v286.scs` and `(*-summer) and (*-winter)` to `tests/test_publish_vdf.py`.

### WR-02: Non-existent symbol `probe_workshop_item_updated` documented in `docs/ARCHITECTURE.md`

**Classification:** WARNING
**File:** `docs/ARCHITECTURE.md:216`
**Issue:** Commit `c490174` added `` `probe_workshop_item_updated` `` to the `## Key Abstractions` table for `src/ets2_realism/publish/smoke_probe.py`, but no function or symbol with that name exists anywhere in `src/`. The actual exported public functions in `src/ets2_realism/publish/smoke_probe.py:56-58` (defined at lines `611` and `665`, and re-exported in `src/ets2_realism/publish/__init__.py:91-93`) are `query_published_file_details` and `run_post_upload_smoke_probe`.

**Fix:** Update `docs/ARCHITECTURE.md:216` to cite the real exported entrypoints:
```markdown
| `run_phase_a_release`, `run_local_workshop_sync`, `run_local_promods_sync`, `query_published_file_details` / `run_post_upload_smoke_probe` & quarantined `workflow_summary.py` | `src/ets2_realism/publish/{release,gate,steamcmd,smoke_probe,ledger,local_sync,promods_sync,workflow_summary}.py`, `audit/workflow_summary.py` | ...
```

## Info

### IN-01: Phantom requirement — private 1-line `_is_dir_junction` compatibility wrappers retained after Python <3.12 fallback removal

**Classification:** INFO
**File:** `src/ets2_realism/validate/workshop.py:85-86` (and `src/ets2_realism/vfs/dir_archive.py:24-25`)
**Category:** necessity
**Issue:** `_is_dir_junction(path: Path) -> bool` in `validate/workshop.py:85-86` and `vfs/dir_archive.py:24-25` originally existed solely to wrap the Python `< 3.12` `getattr(path, "is_junction", None)` fallback. Now that `pyproject.toml:10` enforces `requires-python = ">=3.12"` (where `Path.is_junction()` is always present on all platforms) and both `tests/test_validate_workshop.py:807` and `tests/test_vfs_archives.py:869` already monkeypatch `Path.is_junction` directly (never `_is_dir_junction`), these two private 1-line wrappers guard a lapsed requirement. (By contrast, `src/ets2_realism/publish/_io.py:17` `is_dir_junction` is actively used as a monkeypatch test seam in `tests/test_publish_promods_sync.py` and is appropriately retained.)

**Fix:** Optional cleanup: inline `path.is_junction()` at the 4 call sites in `validate/workshop.py` and 1 call site in `vfs/dir_archive.py` (and remove the legacy `raising=False` arguments in `tests/test_validate_workshop.py:807` and `tests/test_vfs_archives.py:869`), or keep them if module-level helpers are intentionally preferred for parity with `publish/_io.py`.

### IN-02: `format_plain_text_changenote` unconditionally removes `**`, stripping recursive globstars (`**/*.sii`)

**Classification:** INFO
**File:** `src/ets2_realism/publish/vdf.py:172`
**Issue:** `line = line.replace("**", "")` strips every `**` substring unconditionally before `_MD_ITALIC_ASTERISK_RE` runs, converting recursive path globs like `def/country/**/*.sui` into `def/country//.sui` and `**/*.sii` into `/*.sii`.

**Fix:** Replace `line.replace("**", "")` with a targeted bold-asterisk regex such as `_MD_BOLD_ASTERISK_RE = re.compile(r"(?<![/\\])\*\*(?=\S)(.+?)(?<=\S)\*\*(?![/\\])")` so Markdown `**bold**` and `***bold italic***` still strip cleanly while `**/` and `/**` globstars stay intact.

### IN-03: Duplicated 27-line standalone wheel smoke bash block across `quality` and `compat-py312` in `ci.yml`

**Classification:** INFO
**File:** `.github/workflows/ci.yml:55-82` (duplicated at `.github/workflows/ci.yml:113-140`)
**Issue:** The isolated external-CWD wheel smoke script is duplicated verbatim between `quality` and `compat-py312` with only `--python 3.14` vs `--python 3.12` differing, even though `UV_PYTHON` is already defined in both jobs' `env:` blocks. Future updates to the smoke command matrix must be applied in two places (though `tests/test_cli_scaffold.py:640-708` currently guards drift).

**Fix:** Optional maintainability improvement: parameterize via `--python "$UV_PYTHON"` or extract a tiny checked-in smoke script if additional Python versions are added later.

---

_Reviewed: 2026-12-29T13:51:53Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
