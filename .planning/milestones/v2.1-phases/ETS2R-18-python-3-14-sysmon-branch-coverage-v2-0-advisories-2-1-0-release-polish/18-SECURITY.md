---
phase: "18"
slug: "python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
created: "2026-12-29"
---

# Phase 18 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Local filesystem / workshop dirs -> `publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | Untrusted directory trees or Windows NTFS directory junctions cross into offline validation, VFS traversal, and atomic publish I/O | Filesystem paths / directory metadata |
| Markdown changelog text -> `publish/vdf.py::format_plain_text_changenote()` | Arbitrary Markdown lines cross regex transformation before writing Steamworks update VDFs | Plain-text / Markdown strings (<= 8,000 UTF-8 bytes) |
| External Valve CDN (`steamstatic.com`) -> `.github/workflows/phase-a-release.yml` | Remote SteamCMD tarball download crosses into CI runner `$RUNNER_TEMP/steamcmd` | Remote binary archive |
| Local ProMods `.scs`/`.zip` archives -> `publish/promods_sync.py` & `cli/publish_cmd.py` | Malformed, encrypted, or unsupported-compression user archives cross into ProMods build and sync orchestration | Binary archive payloads & manifest text |
| Local JSON config & CLI args -> `scripts/local_workshop_sync.ps1` | Mixed-case enums, contradictory booleans, or explicit `:$false` switches cross from operator config into PowerShell arg assembly | Operator configuration parameters |
| Local filesystem paths -> `publish/promods_sync.py::_scrub_sensitive_text()` | Spaced Windows/POSIX/UNC user paths and archive filenames must be redacted before reaching error summaries | Diagnostic error strings / local paths |
| Third-party GitHub Actions -> `.github/workflows/*.yml` | External actions (`checkout`, `setup-uv`) execute inside CI runners with repository context | Repository code & workflow runner env |
| Workflow `env:` / `permissions:` -> `compat-py312` job | Runner credentials and token permissions bound what `compat-py312` can access on PRs/pushes | GitHub token scopes |
| Python `3.14` dev/CI runtime -> Python `3.12` supported user base | Static lint/type config in `pyproject.toml` prevents 3.13/3.14-only APIs from breaking `>=3.12` users | Python source & typing contracts |
| Coverage measurement -> CI release quality gate (`--cov-fail-under=85`) | Coverage exclusions or pragma annotations directly affect whether untested error-handling paths can pass CI undetected | Coverage instrumentation & report config |
| Package manifest (`pyproject.toml`) -> lockfile (`uv.lock`) & wheel (`dist-wheel/*.whl`) | Version bump touches lockfile and standalone distributable wheel installed by end users | Package metadata & locked dependency hashes |
| Public documentation (`USER_DOCS`) -> MIT / CC BY 4.0 clean-room legal compliance | Documentation edits must never introduce copyleft/restricted sources (`CC BY-SA`, `ODbL`, `GlobalPetrolPrices`) or stale install versions | Public Markdown documentation |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-18-01 | Tampering / Information Disclosure | `publish/_io.py:is_dir_junction`, `validate/workshop.py`, `vfs/dir_archive.py` | high | mitigate | `src/ets2_realism/publish/_io.py:17-19` (`is_dir_junction` -> `path.is_junction()`), `src/ets2_realism/validate/workshop.py:86,189,271-272` (direct `path.is_junction()` across all 4 Workshop boundary guards), `src/ets2_realism/vfs/dir_archive.py:98-113` (direct `dpath.is_junction()` containment & cycle pruning); verified via `tests/test_publish_vdf.py`, `tests/test_validate_workshop.py`, `tests/test_vfs_archives.py`, `tests/test_cli_scaffold.py` | closed |
| T-18-02 | Denial of Service | `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE`, `_MD_BOLD_ASTERISK_RE` | medium | mitigate | `src/ets2_realism/publish/vdf.py:24,41-48,118-130,166-214` (linear non-backtracking regexes applied per line under `MAX_CHANGENOTE_UTF8_BYTES = 8_000` cap, re-checked in `WorkshopUpdateVdfSpec._validate_changenote`); adversarial 8k/25k-char ReDoS benchmark ran in 0.20ms-1.43ms; 47/47 tests passed in `tests/test_publish_vdf.py` | closed |
| T-18-03 | Denial of Service | `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) | medium | mitigate | `.github/workflows/phase-a-release.yml:342` and `:497` enforce `curl -fsSL --retry 3 --retry-delay 5 --max-time 60` on SteamCMD tarball download; locked verbatim in `tests/test_publish_workflow.py:466-470` | closed |
| T-18-04 | Tampering / Availability | `publish/promods_sync.py`, `cli/publish_cmd.py` (`CR-01`, `WR-01`) | high | mitigate | `src/ets2_realism/publish/promods_sync.py:1244-1273` (per-edition VFS/zlib catch preserving Core isolation), `src/ets2_realism/cli/publish_cmd.py:837-848` (CLI exit-1 catch), `src/ets2_realism/publish/promods_sync.py:665-739` (backslash/quote/control-char rejection + atomic `original_bytes` rollback); verified in `tests/test_publish_promods_sync.py` & `tests/test_publish_local_sync.py` | closed |
| T-18-05 | Repudiation / Integrity | `publish/promods_sync.py` (`WR-02`) | medium | mitigate | `src/ets2_realism/publish/promods_sync.py:194` (`countries_patched: int = Field(ge=1)`), `:1192-1201,1262-1272` (`receipt`/`did_advance` preserved across receipt-write `OSError`), `:1498-1534` (guarded `write_local_promods_ledger()` recovery); verified in `tests/test_publish_promods_sync.py:2068-2263` | closed |
| T-18-06 | Information Disclosure / Tampering | `publish/promods_sync.py` (`WR-03`), `scripts/local_workshop_sync.ps1` (`WR-04`, `WR-05`) | medium | mitigate | `src/ets2_realism/publish/promods_sync.py:93-102,294-331` (spaced Windows/POSIX/UNC path, `local_paths` literals, `promods-*.zip` & username scrubbing), `scripts/local_workshop_sync.ps1:156-254,284-308` (upfront JSON contradiction throws before `uv`, `$PSBoundParameters` `-Switch:$false` precedence, `.ToLowerInvariant()` normalization); verified in `tests/test_publish_promods_sync.py` & `tests/test_publish_local_sync.py` | closed |
| T-18-07 | Tampering | `.github/workflows/ci.yml`, `phase-a-release.yml`, `osm-speed-audit.yml`, `workshop-spike.yml` | high | mitigate | Every `uses:` entry pinned to exact 40-char commit SHA with zero `${{` or inline Python in `run:` blocks (including parameterized `--python "$UV_PYTHON"` wheel smoke); verified in `tests/test_publish_workflow.py` & `tests/test_cli_scaffold.py` | closed |
| T-18-08 | Elevation of Privilege | `.github/workflows/ci.yml` (`compat-py312`) | high | mitigate | `.github/workflows/ci.yml:10-11,84-96` enforces `permissions: contents: read` and `persist-credentials: false` with zero write scopes; locked with positive & negative assertions in `tests/test_cli_scaffold.py` & `tests/test_publish_workflow.py` | closed |
| T-18-09 | Tampering / Regression | `pyproject.toml` (`requires-python`, `ruff.target-version`, `basedpyright.pythonVersion`) | medium | mitigate | `pyproject.toml:10,63,72` keeps `requires-python = ">=3.12"`, `target-version = "py312"`, and `pythonVersion = "3.12"` locked; asserted in `tests/test_cli_scaffold.py:350,371,374` | closed |
| T-18-10 | Repudiation / Integrity | `pyproject.toml` `[tool.coverage.report]`, `src/ets2_realism/`, `tests/` | medium | mitigate | `pyproject.toml:89-102` sets `branch = true`, omits hardcoded `core`, preserves `exclude_also`, zero `# pragma: no cover`/`no branch` additions in `src/`, empirical Python 3.14 `sysmon` coverage 89.91% (`0` `CoverageWarning`); locked in `tests/test_cli_scaffold.py:389-406` | closed |
| T-18-11 | Tampering | `pyproject.toml`, `uv.lock`, `src/ets2_realism/__init__.py` | high | mitigate | `pyproject.toml:7` & `src/ets2_realism/__init__.py:10` at `2.1.0`; `git diff --unified=0 94e3a61870..HEAD -- uv.lock` strictly self-version-only (`1.1.0` -> `2.1.0`); `test_paths_discovery.py`, `test_zero_gpl_dependencies_in_lockfile_and_metadata`, and `test_uv_lock_contains_verified_packages` passed | closed |
| T-18-12 | Information Disclosure / Legal Compliance | `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md` | medium | mitigate | `tests/test_docs_sync.py:31,612-662` bans `\b1\.1\.0\b` across all 6 `USER_DOCS`, enforces `2.1.0` + v2.1 token parity and clean-room taint checks; `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `ets2-realism audit taint` (`files_scanned=233, violations=0`) passed | closed |
| T-18-SC | Tampering | Supply chain (`uv.lock` & local CPython 3.14 provisioning) | high | mitigate | Self-version-only offline lockfile update (`1.1.0` -> `2.1.0`), zero external package/hash mutations, `.python-version` absent, official `uv`-managed CPython 3.14 active in `.venv` (`--locked`), verified by lockfile & GPL gates | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-29 | 13 | 13 | 0 | gsd-security-auditor (ASVS Level 2) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-29
