---
phase: "14"
slug: "live-friday-phase-b-auto-publish-cutover-fallback-hardening"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
created: "2026-12-25"
---

# Phase 14 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `workflow_dispatch` override flag → `publish/gate.py` | Operator override flag requests bypassing Core fetch anomalies without weakening Offline SCS Workshop Validator or license-taint safety | Boolean `allow_core_anomalies` + JSON reports |
| Local Windows PC / `steamcmd.exe` → `publish/steamcmd.py` | Local `cached_login` runner handles Steam username, ephemeral `+runscript`, and SteamCMD stdout/stderr without leaking credentials or modifying native Steam cache | Steam username, VDF path, scrubbed process output |
| Artifact receipts & candidate changelogs → `publish/ledger.py` | Untrusted/partial receipts or symlinked changelog paths must never corrupt `state/published.json` or advance failed editions | Receipt JSON, candidate `PublishedEditionState`, `CHANGELOG_*.md` |
| Gate findings, alerts, & workflow metadata → `publish/workflow_summary.py` | Dynamic strings rendered into public GitHub PRs and `workshop-publish-alert` issues must not inject HTML/Markdown or expose raw SteamCMD logs | Gate findings, allowlisted receipt metadata, job outcomes, run URL |
| Local config JSON (`scripts/local_workshop_sync.local.json`) → `scripts/local_workshop_sync.ps1` | Local user settings parsed on Windows PC must never execute arbitrary PowerShell or store passwords/TOTP secrets | Non-secret JSON settings (`steamcmd`, `steam_username`, Workshop IDs) |
| Downloaded GitHub bundle → `publish/local_sync.py` → local `steamcmd.exe` & git working tree | Bundle must be verified on `master` branch, checked for symlinks/containment, and freshly validated offline before upload; git mutations must be opt-in, allowlisted, and non-destructive | Downloaded `phase-a-release-bundle`, local `state/published.json`, allowlisted git files |
| `workflow_dispatch` inputs & repo `vars.*` → GitHub Actions `run:` shells | Untrusted or malformed input strings crossing into bash scripts could cause command injection | `dry_run`, `target_edition`, `force_publish_override`, `WORKSHOP_LAYOUT`, `STEAM_AUTH_MODE` |
| `build-and-validate` / `finalize-release` ↔ `publish-workshop-{summer,winter}` | Steam credentials (`workshop-summer`/`workshop-winter` GitHub Environments) must never leak into build/test or Git-write jobs, and write `GITHUB_TOKEN` permissions must never leak into SteamCMD jobs | Step-scoped `STEAM_*` secrets, `GITHUB_TOKEN`, receipt artifacts |
| Third-party GitHub Actions ecosystem → Release workflow | Unpinned tags or third-party SteamCMD/PR/issue Actions introduce supply-chain and token-leak risks | 40-char SHA-pinned official Actions, native `gh` CLI & Valve `steamcmd_linux.tar.gz` |
| Operator documentation (`docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`) → Maintainer PC & GitHub Settings | Misleading runbook commands could expose primary Steam account credentials, run Task Scheduler under `SYSTEM`, or lose `mod_items_data.sii` mappings | Operator setup instructions & Task Scheduler PowerShell snippet |
| Documentation & script assets → Public `MIT` / `CC BY 4.0` repository | Clean-room license boundaries and workstation privacy must stay intact across all new docs and scripts | Checked-in `.md`, `.ps1`, `.cmd`, `.yml`, `.py` files |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-14-01 | Tampering | `src/ets2_realism/publish/gate.py` (`allow_core_anomalies`) | high | mitigate | `gate.py:71-73,214-217,230-441` — strict bool validation; Core anomalies partitioned to `anomaly_findings`, while missing validation reports, Offline SCS Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`), and `validation_ok=False` stay unconditionally in `validator_findings`; wired through `cli/publish_cmd.py`, `publish/local_sync.py`, and `phase-a-release.yml` | closed |
| T-14-02 | Information Disclosure | `src/ets2_realism/publish/steamcmd.py` (`cached_login`) | high | mitigate | `steamcmd.py:34-37,173-189,269-274,330-352,656-676,694-790,819-896` — rejects `password`/`shared_secret_b64`/`config_vdf_b64` with static `ValueError`; redacts `SteamCmdCredentials.__repr__/__str__`; case-insensitive username + pattern scrubbing across all paths; generic `_CACHED_LOGIN_REFRESH_HINT`; native `HOME`/`XDG_DATA_HOME` preserved | closed |
| T-14-03 | Tampering | `src/ets2_realism/publish/steamcmd.py` (`upload.runscript` & `working_dir`) | medium | mitigate | `steamcmd.py:227-235,259-260,291-306,511-524,556-562,646-653,682-692,806-808,883-930` — `validate_runscript_token()`; `resolve_steamcmd_executable()` (`CR-04`); `0700` temp `work_dir` + `0600` `upload.runscript`; `secure_shred_file()` + `rmtree` in `finally:`; pre/post-run VDF `publishedfileid` parity | closed |
| T-14-04 | Tampering | `src/ets2_realism/publish/ledger.py` (`finalize_published_ledger`) | high | mitigate | `ledger.py:192-211,247-250,357-380` — rejects `promote_candidates_without_receipts=True` with any receipt; pre-validates symlink/junction/containment on promoted changelogs before disk writes; atomic `_write_bytes_atomic()` (`os.replace()`); gated on `GATE_ALLOWED == 'true'` in `phase-a-release.yml:664-694` | closed |
| T-14-05 | Tampering | `src/ets2_realism/publish/workflow_summary.py` (`render_publish_alert_issue_markdown`, `render_release_pr_body_markdown`) | medium | mitigate | `workflow_summary.py:22,118-145,203-246,294-398,401-528` & `changelog.py:68-80` — `_sanitize_markdown_inline()` across every dynamic field; `_truncate_alert_markdown()` enforcing `<= 58,000` chars (`WR-05`) and LF-only output on both alert issues and PR bodies | closed |
| T-14-06 | Information Disclosure | `src/ets2_realism/publish/workflow_summary.py` (`render_publish_alert_issue_markdown`) | high | mitigate | `workflow_summary.py:211-237,361,503` — `_format_receipt_summary_bullet()` renders strictly allowlisted receipt metadata and never accesses or emits `receipt.diagnostics` or raw SteamCMD logs | closed |
| T-14-07 | Elevation of Privilege | `scripts/local_workshop_sync.ps1` | high | mitigate | `scripts/local_workshop_sync.ps1:70-174` — `ConvertFrom-Json` only (zero dot-sourcing, zero `Invoke-Expression`), strict missing `-ConfigPath` and `PSCustomObject` checks (`WR-02`), case-insensitive forbidden secret-key rejection, allowlisted `target_edition`/`layout`, typed array `& uv @uvArgs`, PowerShell AST verified (`PS1_AST_OK`) | closed |
| T-14-08 | Tampering | `src/ets2_realism/publish/local_sync.py` | high | mitigate | `local_sync.py:56,214-312,344-345,412-489,554-575,601-675,720-727,801-857` — `--branch master` default (`CR-02`), `_is_symlink_or_junction()` + `_assert_safe_bundle_path()` across all bundle files (`CR-03`), fresh `validate_workshop_package()` + `evaluate_publish_anomaly_gate()`, total-failure guard (`WR-01`), opt-in `git_commit`/`git_push` (default `False`), allowlisted staging of modified files only, plain `git push` (never `--force`) | closed |
| T-14-09 | Information Disclosure | `src/ets2_realism/cli/publish_cmd.py` & `.gitignore` | high | mitigate | `.gitignore:27` ignores `scripts/local_workshop_sync.local.json`; `cli/publish_cmd.py:336-363,433-451,911-1012,1085-1203` exposes zero password/TOTP/`config_vdf` CLI argv flags, reads only `STEAM_USERNAME` in `cached_login`, and rejects `--json` in `GITHUB_ACTIONS=true` + `totp` mode | closed |
| T-14-10 | Denial of Service | `src/ets2_realism/publish/local_sync.py` | medium | mitigate | `local_sync.py:1-46,64-65,701-717` — zero `fetch`/`httpx`/`openpyxl` imports (never invokes live fetch); idempotent local `state/published.json` `payload_sha256` skip unless `force=True`; bounded `gh`/`git` subprocess timeouts (`180s`/`120s`) | closed |
| T-14-11 | Elevation of Privilege | `.github/workflows/phase-a-release.yml` (`workflow_dispatch` & `run:` blocks) | critical | mitigate | `phase-a-release.yml:7-30,71-114,296-392,461-557,626-629,697,751-757,807-812` — `schedule` & `workflow_dispatch` triggers only (zero `pull_request`/`pull_request_target`), zero `${{ }}` in `run:`, inputs/vars via `env:` + bash `case` allowlists, `schedule \|\| refs/heads/master` ref guards on uploads & alert issues (`WR-04`), verified by `tests/test_publish_workflow.py` | closed |
| T-14-12 | Information Disclosure | `.github/workflows/phase-a-release.yml` (4-job secret boundaries & artifacts) | critical | mitigate | `phase-a-release.yml:39-265,267-413,415-578,580-825` — step-scoped `STEAM_*` inside `workshop-{summer,winter}` environments only, zero Steam secrets/environments/`steamcmd` in `build-and-validate` or `finalize-release`, receipt-only uploads (`summer-receipt.json`, `winter-receipt.json`), verified by `_extract_job_block()` tests | closed |
| T-14-13 | Elevation of Privilege | `.github/workflows/phase-a-release.yml` (`permissions:` & `persist-credentials`) | high | mitigate | `phase-a-release.yml:32-33,57-59,273,278-281,423,429-432,589-595` — top-level `permissions: { contents: read }`, `persist-credentials: false` on all 3 read-only jobs, write permissions strictly on secret-free `finalize-release`, opt-in `vars.ENABLE_CLOUD_PHASE_B == 'true'` | closed |
| T-14-14 | Tampering | `.github/workflows/phase-a-release.yml` (Action supply chain & inline code) | high | mitigate | `phase-a-release.yml:57,62,251,279,284,292,407,430,435,443,572,595,598,607,613` — all 4 Actions pinned to immutable 40-char lowercase hex SHAs matching `workshop-spike.yml`, zero inline YAML Python, zero Docker, zero third-party SteamCMD/PR/issue Actions | closed |
| T-14-15 | Information Disclosure | `docs/WORKSHOP_PUBLISHING.md` | high | mitigate | `docs/WORKSHOP_PUBLISHING.md:14,100-139,225-240,268,275,306-315` — explicit warning against putting primary account `76561198446171414` in GitHub secrets, PS 5.1-compatible same-user Task Scheduler (`NEVER NT AUTHORITY\SYSTEM`, `-WorkingDirectory $steamCmdDir`, `-NoPause`, `WR-03`), mandatory `mod_items_data.sii` backup warning, local-first ordering | closed |
| T-14-16 | Tampering | `docs/{CLI_REFERENCE,WORKSHOP_PUBLISHING,ARCHITECTURE}.md` | medium | mitigate | Verified live: `tests/test_docs_sync.py` + `tests/test_publish_workflow.py` (`28 passed`, 100% `build_parser()` parity, zero stale/workstation tokens, UTF-8 no-BOM LF hygiene) and `ets2-realism audit taint --json` (`233` files scanned, `0` violations) | closed |
| T-14-SC | Tampering | `pyproject.toml`, `uv.lock`, `.github/workflows/workshop-spike.yml` | high | mitigate | Verified via `git diff --exit-code aab9145ff13357382b0544a8444814383c91fcb3..HEAD -- pyproject.toml uv.lock .github/workflows/workshop-spike.yml` (exit `0`, zero diff, zero new PyPI dependencies) | closed |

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
| 2026-12-25 | 17 | 17 | 0 | gsd-security-auditor (ASVS L2, `block_on: medium`) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-25
