---
phase: "10"
slug: "ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs"
status: verified
threats_open: 0
asvs_level: 2
created: "2026-12-07"
---

# Phase 10 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail (`ASVS Level 2`, `block_on: medium`).

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `dist/fetch_summary.json` -> `publish/workflow_summary.py` | Upstream feed error messages captured during online fetch rendered into GitHub Step Summary and Release PR Markdown | Untrusted upstream HTTP/provider alert strings |
| `dist/release_summary.json` -> `$GITHUB_OUTPUT` | Serialized release summary fields formatted as `key=value` output lines read by GitHub Actions runner | Release booleans and edition identifiers |
| `dist/audit/osm_speed_drift_report.{json,md}` -> `audit/workflow_summary.py` & `$GITHUB_OUTPUT` | Read-only external OSM/westnordost drift findings rendered into Step Summary, rolling Issue body, and step outputs | Untrusted external OSM tags, drift strings, and Markdown text |
| `publish/` <-> `audit/` & `fetch/` | Clean-room `MIT` / `CC BY 4.0` release boundary vs quarantined `ODbL` / `CC BY-SA` audit and online HTTP layers | Python module import graph (enforced via AST walls) |
| Third-party GitHub Actions -> CI, Release & Audit Runners | `actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact` executing inside read-only (`ci.yml`), issue-write (`osm-speed-audit.yml`), and repo/PR-write (`phase-a-release.yml`) workflows | Runner `$GITHUB_TOKEN`, optional step-scoped API secrets, checkout git credentials |
| Untrusted PR code & workflow `run:` blocks -> Runner & `ets2-realism` CLI | Pull request code and shell scripts invoking CLI subcommands and isolated `/tmp` wheel smoke test | Workspace files, runner env files (`$GITHUB_OUTPUT`, `$GITHUB_STEP_SUMMARY`), built `.whl` |
| Public docs & `.planning/config.json` -> Users, Contributors & GSD Tooling | Install guides, CLI reference, architecture docs, and project metadata | Shell commands, path discovery rules, licensing/quarantine guidance |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-10-01 | Tampering | `src/ets2_realism/publish/workflow_summary.py` (`render_release_github_outputs`) | high | mitigate | `_format_github_output_line()` (`publish/workflow_summary.py:149-155,196-207`) rejects empty keys and `=`/`\r`/`\n` in keys/values behind strict `PhaseAReleaseSummary.model_validate_json()` (`cli/publish_cmd.py:143-146`); verified in `tests/test_workflow_summary.py:379-416` | closed |
| T-10-02 | Tampering | `src/ets2_realism/publish/workflow_summary.py` (`render_fetch_step_summary_markdown`, `render_release_pr_body_markdown`) | medium | mitigate | `_sanitize_markdown_inline()` (`publish/changelog.py:62-76`) collapses whitespace, escapes `\` -> `\\` first (`WR-02`), neutralizes `` ` ``/`<`/`>`/`|`/`[`/`]`, caps lengths with `.rstrip("\\")`; counters enforce non-bool `int` via `_read_int()` (`publish/workflow_summary.py:46-64,94-193`); verified in `tests/test_workflow_summary.py:284-341,1428-1443` | closed |
| T-10-03 | Tampering | `src/ets2_realism/publish/workflow_summary.py` & `src/ets2_realism/cli/publish_cmd.py` | high | mitigate | Strictly stdlib + `normalize.currencies` + `publish.{changelog,release}` imports (`publish/workflow_summary.py:3-15`, `cli/publish_cmd.py:3-35`; zero `fetch/`/`audit/`); enforced by AST wall `tests/test_cli_scaffold.py:505-524,551-560,584-608` | closed |
| T-10-04 | Denial of Service | `src/ets2_realism/cli/publish_cmd.py` & `src/ets2_realism/cli/_common.py` | medium | mitigate | Rejects `--append` without `--out` pre-I/O, enforces strict JSON `dict` (`load_fetch_summary_json`) and `ConfigDict(strict=True, extra="forbid")` `PhaseAReleaseSummary`, fails fast (exit `1`) on missing/corrupt inputs (keeping documented `pr-body` missing-file fallback at `publish_cmd.py:137-138`), atomic `_write_bytes_atomic` overwrite vs inode-preserving `--append` (`cli/_common.py:46-80`); verified in `tests/test_workflow_summary.py:419-436,514-709` | closed |
| T-10-05 | Tampering | `src/ets2_realism/audit/workflow_summary.py` (`render_osm_audit_github_outputs`) | high | mitigate | Local `_format_github_output_line()` (`audit/workflow_summary.py:22-38`) rejects empty keys and `=`/`\r`/`\n` in keys/values behind strict `OsmSpeedAuditReport.model_validate_json()` (`cli/audit_cmd.py:176-180`); verified in `tests/test_workflow_summary.py:993-1040` | closed |
| T-10-06 | Tampering | `src/ets2_realism/audit/workflow_summary.py` (`render_osm_audit_step_summary_markdown`, `render_osm_audit_issue_body`) | medium | mitigate | `_sanitize_markdown_inline()` (`audit/osm_speeds.py:112-126`) escapes `\` -> `\\` first (`WR-02`); `render_osm_audit_issue_body()` (`audit/workflow_summary.py:41-102`) enforces `max_chars=58_000` line-boundary truncation + non-LF fallback clamp (`WR-01`, `len <= max_chars`) and `max_chars > 0` / `top_n >= 0` (rejecting `bool` in public renderers); verified in `tests/test_workflow_summary.py:1043-1183,1250-1323,1415-1465` | closed |
| T-10-07 | Tampering | `src/ets2_realism/audit/workflow_summary.py` & `src/ets2_realism/cli/audit_cmd.py` | high | mitigate | Strictly stdlib + `audit.models` + `audit.osm_speeds` imports (`audit/workflow_summary.py:3-12`; zero `publish/`/`package/`/`merge/`/`validate/`/`fetch/`/`openpyxl`); `cli/audit_cmd.py` remains sole repo importer of `ets2_realism.audit`; enforced by `tests/test_cli_scaffold.py:527-560,584-608` and `tests/test_workflow_summary.py:938-973` | closed |
| T-10-08 | Denial of Service | `src/ets2_realism/cli/audit_cmd.py` (`_handle_audit_format_summary`) | medium | mitigate | Pre-I/O checks reject `--append` without `--out`, `--max-chars <= 0`, `--top-n < 0` (`cli/audit_cmd.py:150-196`); strict `ConfigDict(strict=True, extra="forbid")` `OsmSpeedAuditReport.model_validate_json()` catches `(OSError, ValueError, ValidationError)` failing fast with exit `1`; verified in `tests/test_workflow_summary.py:1185-1405` | closed |
| T-10-09 | Tampering | `.github/workflows/ci.yml` (`uses:` steps) | high | mitigate | `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4` and `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` (`.github/workflows/ci.yml:19,24`); enforced by `tests/test_cli_scaffold.py:351-362` and `tests/test_publish_workflow.py:106-129` | closed |
| T-10-10 | Elevation of Privilege | `.github/workflows/ci.yml` (`actions/checkout`) | medium | mitigate | Workflow-level `permissions: contents: read` and `persist-credentials: false` on `actions/checkout` (`.github/workflows/ci.yml:10-11,18-21`); enforced by `tests/test_cli_scaffold.py:365-367,401-402` and `tests/test_publish_workflow.py:142-147,183-186` | closed |
| T-10-11 | Information Disclosure | `.github/workflows/ci.yml` (pytest & wheel smoke steps) | medium | mitigate | Retains `not live_network` in `-m`, zero API secrets, zero `${{` in `run:` blocks, offline wheel build + `uv sync --locked --offline --no-dev --no-install-project` + `uv pip install --offline --no-deps` (`CR-01`) inside isolated `/tmp` venv with `trap` cleanup and `$TMP_SMOKE_DIR/workdir` CWD guard (`.github/workflows/ci.yml:44,49-80`); enforced by `tests/test_cli_scaffold.py:377-396` and `tests/test_publish_workflow.py:131-135,309-313,386-391` | closed |
| T-10-12 | Repudiation | `.github/workflows/ci.yml` (coverage, taint, wheel smoke gates) | medium | mitigate | `COVERAGE_CORE: sysmon` `--cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail`, explicit `uv run --offline ets2-realism audit taint`, and 5-command isolated external-CWD wheel smoke test in required `quality` job (`.github/workflows/ci.yml:41-80`); enforced by `tests/test_cli_scaffold.py:376-397` | closed |
| T-10-13 | Tampering | `.github/workflows/{phase-a-release,osm-speed-audit}.yml` & `tests/test_publish_workflow.py` | high | mitigate | All 6 third-party `uses:` references across both workflows pinned to immutable 40-char lowercase hex commit SHAs (`phase-a-release.yml:31,34,120`, `osm-speed-audit.yml:37,42,69`); enforced universally across `sorted(.github/workflows/*.y*ml)` via `_PINNED_SHA_RE` (`tests/test_publish_workflow.py:15-18,106-129`) | closed |
| T-10-14 | Tampering | `.github/workflows/{phase-a-release,osm-speed-audit}.yml` (`run:` blocks) | high | mitigate | All 6 inline Python heredocs replaced by `uv run --offline ets2-realism {publish,audit} format-summary` (`phase-a-release.yml:65,98,188`, `osm-speed-audit.yml:66,81,93`); enforced universally via `_extract_embedded_python_snippets(run_blocks) == []` (`tests/test_publish_workflow.py:55-103,136-139`, broadened per `IN-02`) | closed |
| T-10-15 | Elevation of Privilege | `.github/workflows/osm-speed-audit.yml` & `.github/workflows/phase-a-release.yml` | medium | mitigate | `persist-credentials: false`, `contents: read` + `issues: write`, zero Git writes on `osm-speed-audit.yml:4-22,32-39`; credentials retained strictly on `phase-a-release.yml:4-18,27-31,166-185` for bot push; PR triggers and `${{` in `run:` blocks forbidden across both (`tests/test_publish_workflow.py:131-151,173-186,265-271,409-430,479-483`) | closed |
| T-10-16 | Information Disclosure | `.github/workflows/phase-a-release.yml` (secrets & un-instrumented pytest) | low | mitigate | Optional API keys (`TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `OPINET_API_KEY`, `CNE_API_TOKEN`) scoped strictly to step-level `env:` of online `fetch` step (`phase-a-release.yml:50-59`, absent from `ci.yml`/`osm-speed-audit.yml`); `pytest` runs fast un-instrumented (`--cov` absent, `phase-a-release.yml:48`); enforced by `tests/test_publish_workflow.py:219-220,286-288,309-313,373-391` | closed |
| T-10-17 | Information Disclosure | `.planning/config.json`, `README.md`, `CONTRIBUTING.md` | low | mitigate | Strict 1-line `"project_code": "ETS2R"` edit (`.planning/config.json:50`), zero `D:\` workstation paths or stale `0.1.0`/`cli.py`/retired portals, explicit read-only clean-room ODbL/CC-BY-SA boundary (`README.md:190`, `CONTRIBUTING.md:76,84-89`); enforced by `tests/test_docs_sync.py:207-236,426-447` | closed |
| T-10-18 | Information Disclosure | `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md` | medium | mitigate | Zero `D:\` or `ETS2Data` workstation paths (generic `<ETS2_*_DIR>` placeholders + documented `paths.py` UNC-rejecting discovery), two-way live `build_parser()` parity (`1.1.0`, `18` commands, all options), explicit read-only ODbL/CC-BY-SA boundaries (`CLI_REFERENCE.md:681`, `ARCHITECTURE.md:100,184-186`), UTF-8 no-BOM LF, and `audit taint --json` (`0` violations); enforced by `tests/test_docs_sync.py:207-447` | closed |
| T-10-SC | Tampering | Supply chain (`pyproject.toml`, `uv.lock`, workflows) | high | mitigate | Zero new external packages added (`pyproject.toml:12-36`, `uv.lock` unchanged), locked offline execution (`uv sync --locked`, `--offline`), and 3-header (`License-Expression`, `License`, `Classifier`) GPL-free lockfile audit enforced in `tests/test_cli_scaffold.py:22-26,245-338` | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on (medium) count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-07 | 19 | 19 | 0 | gsd-security-auditor (ASVS L2) |

---

## Sign-Off

- [x] All threats have a disposition (`mitigate` — 19/19 verified closed at ASVS Level 2)
- [x] Accepted risks documented in Accepted Risks Log (none required)
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-07
