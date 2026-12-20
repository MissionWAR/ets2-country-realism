---
phase: "13"
slug: "phase-b-publishing-primitives-multi-day-hidden-item-verification-spike"
status: open
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 6
asvs_level: 2
created: "2026-12-20"
---

# Phase 13 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `env/caller -> publish/totp.py` | Untrusted/malformed base64 `STEAM_SHARED_SECRET` or clock/threshold inputs cross into cryptographic TOTP derivation and error reporting. | `STEAM_SHARED_SECRET`, timestamps, thresholds |
| `caller/markdown -> publish/vdf.py -> filesystem/Workshop payload` | Untrusted `publishedfileid`, `vdf_path`, `source_workshop_dir`, and `CHANGELOG_{EDITION}.md` cross into KeyValues VDF serialization and Workshop directory staging. | Workshop IDs, paths, changenote text, staged mod files |
| `CI/local JSON files -> publish/gate.py -> Phase B publish decision` | Untrusted `fetch_summary.json`, `ValidationReport` JSONs, `prices.lock.json`, and `release_summary.json` cross into the automated publish allow/block decision boundary without crossing the offline AST DAG wall. | Fetch/validation JSON reports, allow/block exit codes (`0`/`2`/`1`) |
| `env/caller -> publish/steamcmd.py -> SteamCMD subprocess -> receipt/CI logs` | `STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, and `STEAM_CONFIG_VDF` cross into ephemeral `0600` `+runscript`/`config.vdf` files inside isolated `0700` temp dirs while only scrubbed diagnostics exit to receipts and step summaries. | Steam credentials, dynamic 5-char TOTP codes, sanitized receipts |
| `release_summary.json + receipts -> publish/ledger.py -> state/published.json & CHANGELOG_*.md` | Untrusted/on-disk receipt JSONs and candidate states cross into crash-safe atomic ledger & changelog promotion. | `SteamCmdPublishReceipt` JSON, `PublishedEditionState`, changelogs |
| `GitHub Actions trigger -> build-and-validate -> publish-sandbox (workshop-sandbox)` | Untrusted workflow dispatch inputs cross into zero-secret read-only build/validation, then validated artifacts cross into the secret-bearing `workshop-sandbox` environment job. | Dispatch inputs, Workshop artifacts, environment-scoped Steam secrets, receipt-only artifacts |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-13-01 | Information Disclosure | `publish/totp.py:decode_shared_secret()` | high | mitigate | Static `ValueError` messages raised `from None` in `totp.py:48-58`, never echoing secret bytes (`tests/test_publish_steamcmd.py`). | closed |
| T-13-02 | Tampering | `publish/vdf.py:WorkshopUpdateVdfSpec,render_update_vdf()` | high | mitigate | `ConfigDict(strict=True, frozen=True, extra="forbid")`, `publishedfileid > 0`, strict 4-key VDF omitting `title`/`description`/`previewfile`/`visibility`, KeyValues tokenizer in `parse_vdf_publishedfileid()`. | closed |
| T-13-03 | Tampering | `publish/vdf.py:assert_vdf_outside_contentfolder(),write_update_vdf()` | medium | mitigate | `assert_vdf_outside_contentfolder()` resolves both paths and rejects equal or descendant paths (`vdf.py:80-89, 256-261, 454`). | closed |
| T-13-04 | Tampering | `publish/vdf.py:escape_vdf_value(),format_plain_text_changenote()` | high | mitigate | CRLF/CR normalization, C0/DEL control-char rejection, `\`/`"` escaping, and `<= 8_000` UTF-8-byte cap (`vdf.py:61-77, 107-120, 155-233`). | closed |
| T-13-05 | Tampering / Information Disclosure | `publish/vdf.py:stage_workshop_contentfolder(),prepare_steamcmd_upload()` | high | mitigate | Symlink/junction/root-escape/overlap guards present, **OPEN (`WR-01`)**: `prepare_steamcmd_upload()` (`vdf.py:463-467`) passes `baseline_dir=None` directly to `validate_workshop_package()` instead of resolving `DEFAULT_BASELINE_REL` via `resolve_bundled_path()`, silently skipping 1.62 core realism and totem invariants when `--baseline-dir` is omitted. | open |
| T-13-06 | Tampering / Denial of Service | `publish/gate.py` loaders & evaluator | high | mitigate | Rejects missing files, UTF-8 BOMs, corrupt JSON, missing/non-bool `ok`, `bool`-for-`int`, negative ints, and malformed lists fail-closed (`GATE_EXIT_ERROR = 1`). | closed |
| T-13-07 | Integrity / Tampering | `publish/gate.py` Core-vs-Extended rules | high | mitigate | Enforces `VANILLA_36_ISO2S` + `normalize_iso2_alias`, 17-currency `CORE_CURRENCY_CODES`, `core_runtime_fallback_count > 6` excluding `SEEDED_LOCKFILE_SOURCES`, EC WOB recovery check, and Core breaker blocking. | closed |
| T-13-08 | Tampering / Policy Bypass | `publish/gate.py` validator checks | high | mitigate | Blocks (`exit_code=2`) on empty `validation_reports`, `not report.ok`, `error_count > 0`, `warning_count > 0`, non-empty `issues`, or `validation_ok is False`. | closed |
| T-13-09 | Elevation of Privilege / Architecture Drift | `publish/gate.py` AST DAG wall | medium | mitigate | Consumes `fetch_summary.json` solely via `load_fetch_summary_json()` with zero imports from `fetch/`, `merge/`, `audit/`, `cli/`, `httpx`, or `openpyxl`. | closed |
| T-13-10 | Information Disclosure | `publish/steamcmd.py:scrub_steamcmd_output()` | high | mitigate | **OPEN (`WR-02`)**: `scrub_steamcmd_output()` (`steamcmd.py:273-274`) uses case-sensitive `str.replace()`. SteamCMD lowercases usernames in allowlisted `Logging in user '...'` / `for user '...'` lines (`steamcmd.py:67, 77`), leaking mixed-case `STEAM_USERNAME` values into receipts and step summaries. | open |
| T-13-11 | Tampering | `publish/steamcmd.py:validate_runscript_token(),render_steamcmd_runscript()` | high | mitigate | Rejects empty/whitespace/CR/LF/NUL/`"`/control chars with static `ValueError`, emits `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, zero credentials on CLI argv. | closed |
| T-13-12 | Information Disclosure | `publish/steamcmd.py:secure_shred_file(),run_steamcmd_publish()` | high | mitigate | **OPEN (`WR-06`)**: `runscript_path` (`steamcmd.py:646-648`) and `config.vdf` copies (`steamcmd.py:541-543`) are appended to `shred_targets` *after* `_write_secret_file_0600()` returns; a mid-write `OSError` or `chmod` failure skips zero-byte shredding in `finally:`. | open |
| T-13-13 | Tampering / Information Disclosure | `publish/steamcmd.py` `config_vdf` isolation & shredding | high | mitigate | Isolated `0700` temp `HOME`/`XDG_DATA_HOME` present, **OPEN (`WR-06`)**: `xdg_cfg_path` and `legacy_cfg_path` are written (`steamcmd.py:541-542`) before `shred_targets.extend(...)` (`steamcmd.py:543`), risking unshredded `ConnectCache` bytes on second-write or `chmod` error. | open |
| T-13-14 | Repudiation / Tampering | `publish/steamcmd.py:evaluate_steamcmd_output(),run_steamcmd_publish()` | high | mitigate | Enforces `bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.`, zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` stdout match, and post-run VDF parity before emitting `ok=True`. | closed |
| T-13-15 | Denial of Service | `publish/steamcmd.py` auth failure non-retry | medium | mitigate | Strictly single upload invocation with zero blind retry loops across all 4 Steam auth failure classes (`Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`, `Cached credentials not found`). *(Note: also fix unmapped `WR-05` timeout finiteness/positivity validation.)* | closed |
| T-13-16 | Integrity / Tampering | `publish/steamcmd.py:SteamCmdPublishReceipt`, `publish/ledger.py:finalize_published_ledger()` | high | mitigate | **OPEN (`WR-04`)**: `SteamCmdPublishReceipt` (`steamcmd.py:155-177`) has no `@model_validator` enforcing `ok=True =>` zero exit codes, all proof flags `True`, and `auth_failure_reason is None`, allowing inconsistent on-disk receipt JSON to advance `state/published.json` and promote changelogs. | open |
| T-13-17 | Spoofing / Tampering | `publish/ledger.py:finalize_published_ledger()` | high | mitigate | Rejects missing/`None` `candidate_state` and cross-checks non-`None` `receipt.payload_sha256` and `receipt.package_version` against `candidate_states[edition]` before any disk write (`ledger.py:253-278`). | closed |
| T-13-18 | Repudiation / Tampering | `publish/ledger.py:finalize_published_ledger()` | medium | mitigate | Rejects duplicate receipts for the same `Season` edition with `ValueError` before state computation or disk writes (`ledger.py:247-251`). | closed |
| T-13-19 | Tampering / Denial of Service | `publish/ledger.py:_write_bytes_atomic(),write_published_ledger()` | high | mitigate | Same-dir `NamedTemporaryFile` + `os.replace()` + `except BaseException:` `.tmp` unlink for `state/published.json` and changelogs; pre-validates missing/symlink/junction/root-escape source changelogs before any write (`ledger.py:194-217, 327-353`). | closed |
| T-13-20 | Information Disclosure | `cli/publish_cmd.py:_handle_publish_steamcmd_run()` | high | mitigate | **OPEN (`WR-03`)**: `_handle_publish_steamcmd_run()` (`cli/publish_cmd.py:296-302, 327-328`) permits combining `--json` with `GITHUB_ACTIONS=true` in `totp` mode, mixing `::add-mask::<code>\n` and receipt JSON on `sys.stdout` (corrupting JSON and risking unmasked TOTP capture when stdout is redirected). | open |
| T-13-21 | Information Disclosure | `cli/publish_cmd.py:_read_steamcmd_credentials_from_env()` | high | mitigate | Zero credential CLI argv flags on `publish steamcmd-run`; reads strictly from `os.environ` with static missing-var `ValueError` messages never echoing env values (`publish_cmd.py:220-245, 678-776`). | closed |
| T-13-22 | Tampering / Injection | `publish/workflow_summary.py`, `cli/publish_cmd.py` | medium | mitigate | Sanitizes all dynamic receipt fields and diagnostics via `_sanitize_markdown_inline()` and writes via inode-preserving `_emit_text_output(..., append=True)` (`workflow_summary.py:215-288`, `cli/_common.py:70-82`). | closed |
| T-13-23 | Repudiation / Policy Bypass | `cli/publish_cmd.py` exit codes & receipt persistence | high | mitigate | `publish gate` maps strictly to `0`/`2`/`1`; `publish steamcmd-run` unconditionally persists sanitized `--receipt-out` on pass and fail and returns `0` iff `receipt.ok is True` else `1` (`publish_cmd.py:185-217, 273-348`). | closed |
| T-13-24 | Elevation of Privilege / Information Disclosure | `.github/workflows/workshop-spike.yml` | high | mitigate | Zero `pull_request`/`pull_request_target` triggers; `build-and-validate` has zero Steam secrets/`environment:`/`steamcmd`; all Steam secrets confined to `publish-sandbox` under `environment: workshop-sandbox` (`tests/test_publish_workflow.py:617-706`). | closed |
| T-13-25 | Tampering / Injection | `.github/workflows/workshop-spike.yml` `run:` blocks | high | mitigate | Zero `${{ }}` inside `run:`, env-only input/secret passing, zero inline Python, `SPIKE_EDITION` shell `case` validation, `uv run --offline ets2-realism ...` CLI invocations (`tests/test_publish_workflow.py:130-150, 700-705`). | closed |
| T-13-26 | Tampering | `.github/workflows/workshop-spike.yml` Actions & SteamCMD binary | high | mitigate | All 4 Actions pinned to 40-char commit SHAs; Valve native `steamcmd_linux.tar.gz` + `lib32gcc-s1` only; zero third-party SteamCMD Actions/Docker; re-runs `validate workshop` and `audit taint` after artifact download. | closed |
| T-13-27 | Information Disclosure | `.github/workflows/workshop-spike.yml` logs & artifact uploads | high | mitigate | Zero `set -x`, zero `~/Steam/logs/*` reads, staging/VDF strictly under `$RUNNER_TEMP`, `if: always()` artifact upload strictly scoped to `dist/receipts/workshop-spike-receipt.json`. | closed |
| T-13-28 | Tampering / Repudiation | `.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md` | medium | mitigate | Top-level `contents: read`, `persist-credentials: false` on both checkouts, zero Git writes, dormant commented cron, explicit `76561198446171414` live-item protection and mandatory `mod_items_data.sii` backup warning. | closed |
| T-13-SC | Tampering | PyPI supply chain (`pyproject.toml`, `uv.lock`) | high | mitigate | Zero new PyPI dependencies added across Phase 13 (`git diff --stat master -- pyproject.toml uv.lock` empty). | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above `workflow.security_block_on: medium` count toward `threats_open`*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-20 | 29 | 23 | 6 | `gsd-security-auditor` (ASVS Level 2, `block_on: medium`) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [ ] `threats_open: 0` confirmed *(currently 6 blocking-open: `T-13-05`, `T-13-10`, `T-13-12`, `T-13-13`, `T-13-16`, `T-13-20` — all map 1:1 to `13-REVIEW.md` warnings `WR-01`–`WR-04`, `WR-06`; also fix `WR-05` timeout validation)*
- [ ] `status: verified` set in frontmatter

**Approval:** blocked (6 open threats — fix `WR-01`–`WR-06` and re-run `/gsd-secure-phase 13`)
