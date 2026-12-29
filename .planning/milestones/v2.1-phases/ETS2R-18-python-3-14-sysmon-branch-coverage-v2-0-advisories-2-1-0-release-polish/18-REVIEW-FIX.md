---
phase: ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
fixed_at: 2026-12-29T15:31:00Z
review_path: .planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-REVIEW.md
iteration: 1
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 18: Code Review Fix Report

**Fixed at:** 2026-12-29T15:31:00Z
**Source review:** `.planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-REVIEW.md`
**Iteration:** 1
**Verification environment:** main checkout (`workflow.use_worktrees=false`, `wt="."`)

**Summary:**
- Findings in scope: 5
- Fixed: 5
- Skipped: 0

## Fixed Issues

### WR-01: `_MD_ITALIC_ASTERISK_RE` corrupts hyphen-bounded wildcard globs in changenotes

**Files modified:** `src/ets2_realism/publish/vdf.py`, `tests/test_publish_vdf.py`
**Commit:** `55a0fcf`
**Status:** fixed
**Applied fix:** Added `-` to the outer lookbehind `(?<![\w/\\*-])` and lookahead `(?![\w/\\*-]|\.\w)` of `_MD_ITALIC_ASTERISK_RE` so hyphen-bounded globs (`promods-*-v285.scs and promods-*-v286.scs`, `(*-summer) and (*-winter)`) remain intact while valid hyphen-containing italics (`*--dry-run*`, `*-5%*`, `*Summer* - *Winter*`, `*foo-bar*`) still strip cleanly. Added regression tests in `tests/test_publish_vdf.py` and verified with `ruff check`, `ruff format --check`, `basedpyright`, and `pytest tests/test_publish_vdf.py` (38 passed).

### WR-02: Non-existent symbol `probe_workshop_item_updated` documented in `docs/ARCHITECTURE.md`

**Files modified:** `docs/ARCHITECTURE.md`
**Commit:** `fc4abac`
**Status:** fixed
**Applied fix:** Replaced the non-existent `` `probe_workshop_item_updated` `` symbol in the `## Key Abstractions` table (`docs/ARCHITECTURE.md:216`) with the actual public entrypoints `` `query_published_file_details` / `run_post_upload_smoke_probe` `` exported by `src/ets2_realism/publish/smoke_probe.py`. Verified with `pytest tests/test_docs_sync.py` (20 passed).

### IN-02: `format_plain_text_changenote` unconditionally removes `**`, stripping recursive globstars (`**/*.sii`)

**Files modified:** `src/ets2_realism/publish/vdf.py`, `tests/test_publish_vdf.py`
**Commit:** `e9d754f`
**Status:** fixed
**Applied fix:** Replaced unconditional `line.replace("**", "")` with linear-time `_MD_BOLD_ASTERISK_RE` (`r"(?<![/\\])\*\*((?![\s/\\])(?:(?!\*\*).)+?(?<=[^\s/\\])|\s+)\*\*(?![/\\])"`), preserving recursive globstars (`def/country/**/*.sui`, `**/*.sii`, `**/*.sii and def/country/**`, `path\**\*.sii`) and arithmetic (`2 ** 3 ** 4`) while continuing to strip `**bold**`, `***bold italic***`, and empty bold markers (`**  **`). Added regression tests in `tests/test_publish_vdf.py` and verified with `ruff check`, `ruff format --check`, `basedpyright`, `pytest tests/test_publish_vdf.py` (47 passed), and `pytest tests/test_publish_steamcmd.py -k changenote` (2 passed), plus ReDoS timing checks (<2.4 ms on 25,000-character adversarial inputs).

### IN-03: Duplicated 27-line standalone wheel smoke bash block across `quality` and `compat-py312` in `ci.yml`

**Files modified:** `.github/workflows/ci.yml`, `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`
**Commit:** `45ff733`
**Status:** fixed
**Applied fix:** Parameterized `uv venv "$TMP_SMOKE_DIR/venv" --python "$UV_PYTHON"` in both `quality` and `compat-py312` jobs of `.github/workflows/ci.yml` using each job's existing `UV_PYTHON` environment pin (`"3.14"` and `"3.12"`), and updated `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py` to enforce `--python "$UV_PYTHON"`, forbid hardcoded `--python 3.14`/`--python 3.12`, and assert verbatim parity between both jobs' smoke `run:` blocks. Verified with `ruff check`, `ruff format --check`, `basedpyright`, and `pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py` (32 passed).

### IN-01: Phantom requirement — private 1-line `_is_dir_junction` compatibility wrappers retained after Python <3.12 fallback removal

**Files modified:** `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py`, `tests/test_validate_workshop.py`, `tests/test_vfs_archives.py`, `tests/test_publish_vdf.py`
**Commit:** `e2f50b6`
**Status:** fixed: requires human verification
**Applied fix:** Removed the private 1-line `_is_dir_junction` wrappers in `src/ets2_realism/validate/workshop.py` and `src/ets2_realism/vfs/dir_archive.py`, inlining `path.is_junction()` at all 4 call sites in `validate/workshop.py` and 1 call site in `vfs/dir_archive.py` (while retaining `src/ets2_realism/publish/_io.py:is_dir_junction` as the active monkeypatch seam). Removed legacy `raising=False` from `Path.is_junction` monkeypatches in `tests/test_validate_workshop.py:807` and `tests/test_vfs_archives.py:869`, and updated `tests/test_publish_vdf.py` to test `publish._io.is_dir_junction` directly while preserving the AST `getattr(..., 'is_junction', ...)` prohibition test. Verified with `ruff check`, `ruff format --check`, `basedpyright`, and `pytest tests/test_publish_vdf.py tests/test_validate_workshop.py tests/test_vfs_archives.py tests/test_cli_scaffold.py` (136 passed). _(Necessity removal — flagged for human confirmation.)_

---

_Fixed: 2026-12-29T15:31:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
