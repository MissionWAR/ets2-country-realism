---
phase: "13"
slug: "phase-b-publishing-primitives-multi-day-hidden-item-verification-spike"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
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
| T-13-03 | Tampering | `publish/vdf.py:assert_vdf_outside_contentfolder(),write_update_vdf()` | medium | mitigate | `assert_vdf_outside_contentfolder()` resolves both paths and rejects equal or descendant paths (`vdf.py:81-89, 257-262, 464`). | closed |
| T-13-04 | Tampering | `publish/vdf.py:escape_vdf_value(),format_plain_text_changenote()` | high | mitigate | CRLF/CR normalization, C0/DEL control-char rejection, `\`/`"` escaping, and `<= 8_000` UTF-8-byte cap (`vdf.py:62-78, 108-121, 156-234`). | closed |
| T-13-05 | Tampering / Information Disclosure | `publish/vdf.py:stage_workshop_contentfolder(),prepare_steamcmd_upload()` | high | mitigate | Symlink/junction/root-escape/overlap guards (`vdf.py:345-443`) + `WR-01` fix (`2fdfe7a`): `prepare_steamcmd_upload()` resolves `DEFAULT_BASELINE_REL` via `resolve_bundled_path()` (`vdf.py:16, 474-488`) and runs full 1.62 core realism & totem validation before `write_update_vdf()` (`tests/test_publish_steamcmd.py:2427-2494`). | closed |
| T-13-06 | Tampering / Denial of Service | `publish/gate.py` loaders & evaluator | high | mitigate | Rejects missing files, UTF-8 BOMs, corrupt JSON, missing/non-bool `ok`, `bool`-for-`int`, negative ints, and malformed lists fail-closed (`GATE_EXIT_ERROR = 1`). | closed |
| T-13-07 | Integrity / Tampering | `publish/gate.py` Core-vs-Extended rules | high | mitigate | Enforces `VANILLA_36_ISO2S` + `normalize_iso2_alias`, 17-currency `CORE_CURRENCY_CODES`, `core_runtime_fallback_count > 6` excluding `SEEDED_LOCKFILE_SOURCES`, EC WOB recovery check, and Core breaker blocking. | closed |
| T-13-08 | Tampering / Policy Bypass | `publish/gate.py` validator checks | high | mitigate | Blocks (`exit_code=2`) on empty `validation_reports`, `not report.ok`, `error_count > 0`, `warning_count > 0`, non-empty `issues`, or `validation_ok is False`. | closed |
| T-13-09 | Elevation of Privilege / Architecture Drift | `publish/gate.py` AST DAG wall | medium | mitigate | Consumes `fetch_summary.json` solely via `load_fetch_summary_json()` with zero imports from `fetch/`, `merge/`, `audit/`, `cli/`, `httpx`, or `openpyxl` (`AST_DAG_ERRORS: 0`). | closed |
| T-13-10 | Information Disclosure | `publish/steamcmd.py:scrub_steamcmd_output()` | high | mitigate | `WR-02` fix (`2732e6c`): `_USER_STATUS_NAME_RE` + `case_insensitive_secrets=(credentials.username,)` across all 7 `scrub_steamcmd_output()` call sites (`steamcmd.py:56-58, 296-339, 548, 615-780`); verified by `tests/test_publish_steamcmd.py:2497-2579`. | closed |
| T-13-11 | Tampering | `publish/steamcmd.py:validate_runscript_token(),render_steamcmd_runscript()` | high | mitigate | Rejects empty/whitespace/CR/LF/NUL/`"`/control chars with static `ValueError`, emits `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, zero credentials on CLI argv (`steamcmd.py:203-262`). | closed |
| T-13-12 | Information Disclosure | `publish/steamcmd.py:secure_shred_file(),run_steamcmd_publish()` | high | mitigate | `WR-06` fix (`21c8a96`): registers `runscript_path` (`steamcmd.py:709-711`) and `config.vdf` paths (`steamcmd.py:593-595`) in `shred_targets` strictly before `_write_secret_file_0600()`, guaranteeing zero-byte overwrite + `flush()` + `os.fsync()` in `finally:` even on `chmod`/mid-write errors (`tests/test_publish_steamcmd.py:2876-2986`). | closed |
| T-13-13 | Tampering / Information Disclosure | `publish/steamcmd.py` `config_vdf` isolation & shredding | high | mitigate | Isolated `0700` temp `HOME`/`XDG_DATA_HOME` (`steamcmd.py:576-598`) + `WR-06` pre-write `shred_targets.extend([xdg_cfg_path, legacy_cfg_path])` (`steamcmd.py:593`) verified via fault injection (`tests/test_publish_steamcmd.py:2876-2943`). | closed |
| T-13-14 | Repudiation / Tampering | `publish/steamcmd.py:evaluate_steamcmd_output(),run_steamcmd_publish()` | high | mitigate | Enforces `bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.`, zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` stdout match, and post-run VDF parity before emitting `ok=True` (`steamcmd.py:371-411, 781-810`). | closed |
| T-13-15 | Denial of Service | `publish/steamcmd.py` auth failure non-retry & timeout guard | medium | mitigate | Strictly single upload invocation with zero blind retry loops across all 4 Steam auth failure classes + `WR-05` fix (`8dd24c8`): `_validate_positive_timeout()` rejects `bool`, `NaN`, `±Inf`, and `<= 0.0` before temp dir creation (`steamcmd.py:504-507, 533-540`; `tests/test_publish_steamcmd.py:2793-2873`). | closed |
| T-13-16 | Integrity / Tampering | `publish/steamcmd.py:SteamCmdPublishReceipt`, `publish/ledger.py:finalize_published_ledger()` | high | mitigate | `WR-04` fix (`95165f6`): `@model_validator(mode="after")` `_validate_ok_invariants` on `SteamCmdPublishReceipt` (`steamcmd.py:168, 186-200`) enforces `ok=True =>` zero exit codes, all 3 proof flags `True`, and `auth_failure_reason is None` at `load_publish_receipt()` / `finalize-ledger` boundary (`tests/test_publish_steamcmd.py:2674-2790`). | closed |
| T-13-17 | Spoofing / Tampering | `publish/ledger.py:finalize_published_ledger()` | high | mitigate | Rejects missing/`None` `candidate_state` and cross-checks non-`None` `receipt.payload_sha256` and `receipt.package_version` against `candidate_states[edition]` before any disk write (`ledger.py:253-278`). | closed |
| T-13-18 | Repudiation / Tampering | `publish/ledger.py:finalize_published_ledger()` | medium | mitigate | Rejects duplicate receipts for the same `Season` edition with `ValueError` before state computation or disk writes (`ledger.py:247-251`). | closed |
| T-13-19 | Tampering / Denial of Service | `publish/ledger.py:_write_bytes_atomic(),write_published_ledger()` | high | mitigate | Same-dir `NamedTemporaryFile` + `os.replace()` + `except BaseException:` `.tmp` unlink for `state/published.json` and changelogs; pre-validates missing/symlink/junction/root-escape source changelogs before any write (`ledger.py:194-217, 327-353`). | closed |
| T-13-20 | Information Disclosure | `cli/publish_cmd.py:_handle_publish_steamcmd_run()` | high | mitigate | `WR-03` fix (`de356e9`): fails fast with `ValueError` when `GITHUB_ACTIONS=true`, `--json`, and `auth_mode == "totp"` are combined (`cli/publish_cmd.py:309-324`), preserving live `::add-mask::<code>\n` stdout masking and directing JSON readers to `--receipt-out` (`tests/test_publish_steamcmd.py:2582-2671`). | closed |
| T-13-21 | Information Disclosure | `cli/publish_cmd.py:_read_steamcmd_credentials_from_env()` | high | mitigate | Zero credential CLI argv flags on `publish steamcmd-run`; reads strictly from `os.environ` with static missing-var `ValueError` messages never echoing env values (`publish_cmd.py:220-245, 685-783`). | closed |
| T-13-22 | Tampering / Injection | `publish/workflow_summary.py`, `cli/publish_cmd.py` | medium | mitigate | Sanitizes all dynamic receipt fields and diagnostics via `_sanitize_markdown_inline()` and writes via inode-preserving `_emit_text_output(..., append=True)` (`workflow_summary.py:215-288`, `cli/_common.py:70-82`). | closed |
| T-13-23 | Repudiation / Policy Bypass | `cli/publish_cmd.py` exit codes & receipt persistence | high | mitigate | `publish gate` maps strictly to `0`/`2`/`1`; `publish steamcmd-run` unconditionally persists sanitized `--receipt-out` on pass and fail and returns `0` iff `receipt.ok is True` else `1` (`publish_cmd.py:185-217, 290-366`). | closed |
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
| 2026-12-20 | 29 | 23 | 6 | `gsd-security-auditor` (ASVS Level 2, `block_on: medium` — initial audit) |
| 2026-12-20 | 29 | 29 | 0 | `gsd-security-auditor` (ASVS Level 2, `block_on: medium` — State A re-audit after `WR-01`–`WR-06` fixes) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-20
