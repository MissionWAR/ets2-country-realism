---
phase: ETS2R-17-4-edition-local-promods-workshop-auto-sync
verified: 2026-12-29T20:24:00Z
status: human_needed
score: 10/10 must-haves verified
covered_files:
  - ".gitignore"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-01-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-01-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-02-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-02-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-03-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-03-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-04-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-04-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-05-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-05-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW-FIX.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-SECURITY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/COVERAGE.md"
  - "docs/CLI_REFERENCE.md"
  - "docs/WORKSHOP_PUBLISHING.md"
  - "scripts/local_workshop_sync.cmd"
  - "scripts/local_workshop_sync.ps1"
  - "src/ets2_realism/cli/publish_cmd.py"
  - "src/ets2_realism/publish/__init__.py"
  - "src/ets2_realism/publish/ledger.py"
  - "src/ets2_realism/publish/local_sync.py"
  - "src/ets2_realism/publish/promods_sync.py"
  - "src/ets2_realism/publish/vdf.py"
  - "tests/test_publish_local_sync.py"
  - "tests/test_publish_promods_sync.py"
  - "tests/test_publish_steamcmd.py"
covered_digest: "v5:sha256:77d42ccaf7fdc8c6fc64827531b60f81827d04e559dd9a11a1681f0b7796fca0"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: human_needed
  previous_score: 10/10
  gaps_closed:
    - "Frontmatter/body status consistency corrected: previous report recorded `status: passed` in frontmatter while body `**Status:** human_needed` listed 3 open end-of-phase human verification items not yet signed off in `17-UAT.md`; both frontmatter and body now honestly report `status: human_needed` per Step 9 Rule 2 and ADR-550 D4."
    - "Prior non-blocking Info anti-pattern closed by Phase 18-02 (`37448ab`, `845e938`): permanent regression unit and PowerShell tests now lock `CR-01` and `WR-01`–`WR-05` in `tests/test_publish_promods_sync.py` (+711 lines, 0 deletions) and `tests/test_publish_local_sync.py` (+448 lines, 0 deletions)."
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Run `scripts\\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real local `<Documents>\\Euro Truck Simulator 2\\mod` ProMods archives (`EU + TGS + ME + MA`) and authenticated `gh` CLI."
    expected: "Downloads `snapshots-latest` verified fail-closed via `SHA256SUMS.txt`, builds ProMods Summer & Winter (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile='promods'` (`0` errors, `0` warnings), emits leak-free plain-text changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean."
    why_human: "Requires the maintainer's real local ProMods `.scs` archives and authenticated `gh` CLI (excluded from offline CI/sandbox per Option C IP boundary and `17-VALIDATION.md` Manual-Only table)."
  - test: "Explicitly review and sign off all 5 ADR-550 D4 judgment-tier `must_haves.prohibitions` (`17-01` Option C public Git IP boundary, `17-02` zero local path/username/archive leakage after `WR-03`/`CR-01` fixes, `17-03` `require_all_packs=True` safety default & strict 4-key VDF metadata preservation after `WR-05` fix, `17-04` strictly opt-in ambient `STEAM_PROMODS_*` env vars, `17-05` zero stored secrets in local JSON/launcher)."
    expected: "Maintainer explicitly confirms all 5 judgment-tier prohibitions hold (`unverified-prohibition — human review recommended`; `17-UAT.md` confirmed the 17 auto-covered deliverables but did not yet record explicit sign-off per prohibition)."
    why_human: "ADR-550 D4 requires explicit end-of-phase human resolution for `verification: judgment` prohibitions; a flagged prohibition must never be silently absorbed into `passed`."
  - test: "Confirm `docs/WORKSHOP_PUBLISHING.md` Windows Task Scheduler runbook (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`, ~`07:00 UTC` Friday) and interactive `steamcmd.exe +login <user> +quit` cached-session recovery ergonomics match the maintainer's workstation workflow."
    expected: "Scheduled/double-click invocation aligns with local timezone and SteamCMD cached-login expiry recovery."
    why_human: "Host-specific Windows Task Scheduler timezone alignment and interactive SteamCMD `cached_login` expiry UX cannot be verified offline (`17-05-PLAN.md` flagged assumption)."
---

# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync Verification Report

**Phase Goal:** Maintainer can rebuild, offline-validate under `profile="promods"`, diff-gate against a private local ledger, and sequentially upload ProMods Summer (`3846827813`) and ProMods Winter (`3846828948`) alongside Core Summer/Winter from one zero-cloud-secret local command or Windows Task Scheduler run without leaking ProMods metadata into public Git state.
**Verified:** 2026-12-29T20:24:00Z
**Status:** human_needed
**Re-verification:** Yes — stale-digest re-verification refresh (#4682) at HEAD `10d8384` after Phase 18 touched 4 of 28 `covered_files` (`docs/CLI_REFERENCE.md`, `src/ets2_realism/publish/vdf.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_promods_sync.py`), plus frontmatter/body status consistency alignment (`human_needed`)

## Re-Verification Delta Summary (`94e3a61..10d8384`)

- **Trigger:** `verification.status` returned `stale` (#4682) because 4 of the 28 `covered_files` changed during Phase 18 after commit `94e3a61`. The remaining 24 `covered_files` (including `.gitignore`, `promods_sync.py`, `local_sync.py`, `ledger.py`, `publish/__init__.py`, `cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd`, `docs/WORKSHOP_PUBLISHING.md`, and `tests/test_publish_steamcmd.py`) are byte-identical to `94e3a61`.
- **Direct `git diff 94e3a61..HEAD` audit of all 4 moved `covered_files` + `pyproject.toml`/`uv.lock`:**
  1. **[docs/CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md)** (`6` lines changed, commit `b892220`): Strictly updated package version references `1.1.0` -> `2.1.0` across 3 lines (intro, wheel install example, `--version` table row). All Phase 17 `--profile`, 9 `publish local-sync` ProMods flags, and `STEAM_PROMODS_*` / `ETS2_MOD_DIR` docs remain intact and pass `test_cli_reference_matches_live_build_parser_version_commands_and_options`.
  2. **[src/ets2_realism/publish/vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py)** (`7` lines changed, commits `a611c52`, `55a0fcf`, `e9d754f`): Added `_MD_BOLD_ASTERISK_RE` and refined `_MD_ITALIC_ASTERISK_RE` in `format_plain_text_changenote()` to preserve wildcard extension/path globs (`(*.sii)`, `(*.sui)`, `**/*.sii`, `promods-*.scs`) while still stripping real Markdown `**bold**` and `*italic*`. `prepare_steamcmd_upload(..., profile=...)`, `PreparedSteamCmdUpload`, strict 4-key VDF staging outside `contentfolder`, and 8,000-byte UTF-8 truncation are untouched; `tests/test_publish_vdf.py` confirms all glob & italic invariants pass.
  3. **[tests/test_publish_promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_promods_sync.py)** (`+711` insertions, `0` deletions, commits `37448ab`, `2656cfd`): Purely additive permanent regression tests locking `CR-01` (`test_promods_sync_cr01_vfs_errors_preserve_core_isolation`), `WR-01` (`test_restamp_promods_manifest_wr01_backslash_rejection_and_atomic_rollback`), `WR-02` (`test_promods_sync_wr02_countries_patched_receipt_preservation_and_ledger_guard`), `WR-03` (`test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip`), and edge-branch tests (`test_promods_sync_ledger_restamp_changelog_and_item_id_edge_branches`).
  4. **[tests/test_publish_local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_local_sync.py)** (`+448` insertions, `0` deletions, commits `845e938`, `2656cfd`): Purely additive permanent regression tests locking `CR-01` CLI catch (`test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly`), `WR-04`/`WR-05` PowerShell launcher enum lowercasing, upfront JSON contradiction rejection, and `-$Switch:$false` overrides (`test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides`), and edge-branch tests (`test_local_sync_gh_download_git_sync_and_arg_validation_edge_branches`).
  5. **`pyproject.toml` & `uv.lock`:** Only Phase 18 self-version bump `1.1.0` -> `2.1.0` (`uv.lock`: 2 lines changed) and `[tool.coverage.run]` `branch = true` (omitting hardcoded `core = "sysmon"`). Zero third-party dependency additions.
- **Closure of prior `ℹ️ Info` anti-pattern:** Phase 18-02 (`37448ab`, `845e938`) permanently locked all 6 `CR-01` and `WR-01`–`WR-05` fixes with dedicated offline unit and `_run_pwsh_redirected` PowerShell tests; zero anti-patterns remain.
- **Companion phase artifacts verified on disk:**
  - `17-SECURITY.md`: `status: verified`, `threats_open: 0`, `16/16` ASVS Level 2 threats closed.
  - `17-VALIDATION.md`: `status: validated`, `nyquist_compliant: true`, `10/10` tasks green (updated in `31671cb`).
  - `17-REVIEW-DISPOSITION.md`: `8/8` fixed (`CR-01`, `WR-01`–`WR-05`, `IN-01`–`IN-02`), `0` open.
  - `COVERAGE.md`: External API coverage matrix passes.
  - `17-UAT.md`: `status: complete` (`18/18 passed` covering the 17 auto-covered deliverables `17-01-D1`..`17-05-D3`), still pending explicit sign-off on the 3 end-of-phase human verification items.
- **Frontmatter/body status consistency (`status: human_needed`):** The previous `17-VERIFICATION.md` had a frontmatter/body divergence (`status: passed` in frontmatter vs `**Status:** human_needed` in body with 3 open `human_verification` items not yet recorded in `17-UAT.md`). Per Step 9 Rule 2 ("`passed` is ONLY valid when the human verification section is empty") and ADR-550 D4 (flagged `verification: judgment` prohibitions must never be silently absorbed into `passed`), both frontmatter `status` and body `**Status:**` now honestly report `human_needed` so execute-phase / `/gsd-verify-work 17` can persist the 3 items into `17-UAT.md`.
- **Regressions:** None (`75 passed` fresh targeted verifier spot-check run at `10d8384` covering `test_publish_vdf.py`, `test_docs_sync.py`, `test_license_taint_gate.py`, `test_cli_scaffold.py` AST DAG walls, `test_publish_promods_sync.py` AST purity/gitignore/`WR-03`, and `test_publish_local_sync.py` `CR-01`; `423 passed, 0 failed` orchestrator-verified regression gate across 12 test modules including all PowerShell launcher & ProMods suites; `ruff check`, `ruff format --check` (`173 files`), `basedpyright` (`0 errors`), PowerShell 5.1 AST parse (`0` errors), `git check-ignore -v` (`.gitignore:30`, exit `0`), `0` debt markers, and `ets2-realism audit taint --json` (`233 files, 0 violations`) all green).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"`, forwards `profile` to `validate_workshop_package()` (`0` errors, `0` warnings), emits strict 4-key update VDFs strictly outside `contentfolder` idempotently and atomically with zero mutable module state, records `profile` on `PreparedSteamCmdUpload`, and `ets2-realism publish steamcmd-prep` exposes `--profile {core,promods}` (ROADMAP SC-1 / `PMSYNC-01` / D-03). | ✓ VERIFIED | Direct diff inspection of [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L431-L498): only regex lines `42-48` & `183` in `format_plain_text_changenote()` changed (glob preservation); `prepare_steamcmd_upload()` & `PreparedSteamCmdUpload` untouched; `test_publish_vdf.py` & `test_publish_steamcmd.py` pass at `10d8384`. |
| 2 | `.gitignore` lists `state/promods_published.local.json` (`git check-ignore -v` exits `0`), `publish/promods_sync.py` implements AST-pure `LocalProModsLedger` v1 (`extra="forbid"`, atomic UTF-8 no-BOM LF I/O, symlink/junction & Core file collision refusal), `publish/ledger.py` widens `resolve_next_package_version()` via private `_VersionedEditionState(Protocol)` keeping `ledger.__all__` untouched, `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` stays frozen to the 4 public Core files, `publish/__init__.py` exports all Phase 17 symbols in RUF022 3-group order, and `wall_specs["publish"]` (`publish/ -/-> merge/`) remains intact (ROADMAP SC-2 / `PMSYNC-02` / D-05). | ✓ VERIFIED | Unchanged since `94e3a61`; re-verified `git check-ignore -v state/promods_published.local.json` exits `0` (`.gitignore:30`), and `test_publish_promods_sync_ast_purity_and_ruf022_all` + `test_phase5_ast_dag_isolation_walls` pass in fresh `75 passed` run at `10d8384`. |
| 3 | `restamp_promods_manifest_version()` performs safe single-build weekly ISO-week `universal/manifest.sii` restamping via `SiiDocument`, rejecting disallowed characters (including backslash `\`) & symlinks/junctions before asserting canonical SHA-256 invariance and re-validating under `profile="promods"`, and restoring original bytes on downstream failure (ROADMAP SC-3 / `PMSYNC-03` / D-12). | ✓ VERIFIED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L632-L710) unchanged since `94e3a61`; now permanently locked by `test_restamp_promods_manifest_wr01_backslash_rejection_and_atomic_rollback` in [test_publish_promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_promods_sync.py#L1905-L1988) (passing in 423-test HEAD gate). |
| 4 | Once the Core anomaly gate allows upload, Core and ProMods enforce bidirectional failure isolation — recording pre-flight and per-edition ProMods failures (including VFS `ProtectedPayloadError`/`UnsupportedCompressionError`, `zlib.error`, `zipfile.BadZipFile`, post-upload receipt write errors, and ledger write errors) as structured `status="failed"` outcomes with sanitized `error_summary`, preserving live receipts, and selectively advancing `state/promods_published.local.json` per confirmed `ok=True` edition without crashing `publish local-sync` or discarding Core's `LocalSyncSummary` (ROADMAP SC-3 / `PMSYNC-03` / D-07, D-09). | ✓ VERIFIED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py) and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py) unchanged since `94e3a61`; now permanently locked by `test_promods_sync_cr01_vfs_errors_preserve_core_isolation`, `test_promods_sync_wr02_countries_patched_receipt_preservation_and_ledger_guard`, and `test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly` (verified in fresh `75 passed` run + 423-test HEAD gate). |
| 5 | `LocalSyncSummary` preserves Core-keyed `editions` while adding `sync_scope`, optional `bundle_dir`/`gate_report`, `promods_editions`, and `promods_finalization`; `run_local_workshop_sync()` enforces pairwise-distinct positive 4-ID validation, Core gate exit-2 blocking across all 4 editions, canonical deterministic order (`Core summer -> Core winter -> ProMods summer -> ProMods winter`), standalone `sync_scope="promods"` Core/Git clean no-op, and clean Core text omission of `ProMods Editions:` (ROADMAP SC-3 / `PMSYNC-03` / D-04, D-06, D-07, D-08). | ✓ VERIFIED | [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py) unchanged since `94e3a61`; `tests/test_publish_local_sync.py` (+448 additive lines, `0` deletions) passing in 423-test HEAD gate. |
| 6 | `ets2-realism publish local-sync` exposes all 9 zero-credential ProMods flags (`--sync-scope`, `--include-promods`, `--promods-only`, `--promods-summer-item-id`, `--promods-winter-item-id`, `--mod-dir`, `--snapshots-dir`, `--promods-state`, `--allow-partial-packs`), rejects all 5 contradictory scope combos with exit `1`, ignores ambient `STEAM_PROMODS_*_ITEM_ID`/`ETS2_MOD_DIR` on Core-only runs, and injects `merge.build_promods_edition` via `_build_promods_for_local_sync()` at the CLI composition root (ROADMAP SC-3 / `PMSYNC-03` / D-01, D-02, D-06, D-15). | ✓ VERIFIED | [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py) unchanged since `94e3a61`; CLI matrix, DI adapter, `CR-01` catch, AST wall (`0` violations), and zero-secret tests passing at `10d8384`. |
| 7 | `resolve_promods_snapshots()` enforces strict non-blending 3-tier precedence (`--snapshots-dir` -> Phase A bundle `dist/snapshots/` -> standalone `--promods-only` `gh release download snapshots-latest`), symlink/junction containment, strict `sync_scope="all"` parity disabling `gh` fallback, and fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` (`ok and checksum_verified`) across all 3 tiers (ROADMAP SC-4 / `PMSYNC-04` / D-10, D-11). | ✓ VERIFIED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L319-L456) unchanged since `94e3a61`; `tests/test_publish_promods_sync.py` passing in 423-test HEAD gate. |
| 8 | `synthesize_promods_changenote()` and ProMods error sanitization emit canonical `EU, TGS, ME, MA` pack labels, sanitized weekly highlights, `<= 8,000` UTF-8 bytes via `format_plain_text_changenote()`, and zero local filesystem path (including spaced Windows/POSIX paths), archive filename (`.scs`/`.zip`), or Windows/Steam username leakage in changenotes or `error_summary` (ROADMAP SC-4 / `PMSYNC-04` / D-13 / `17-02` prohibition). | ✓ VERIFIED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py) unchanged; `vdf.py::format_plain_text_changenote()` glob-preservation refinement verified clean by `test_changenote_preserves_globs_and_strips_markdown_italics`; `WR-03` permanently locked by `test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip` (all 4 parametrized cases passed in fresh `75 passed` run at `10d8384`). |
| 9 | `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, UTF-8 no-BOM LF-only, `local_workshop_sync.cmd` forwarding `%*`) enforces strict `$PSBoundParameters` precedence (`CLI > env > local JSON > default`) including explicit `-$Switch:$false` overrides, lowercase enum normalization, strict JSON booleans via `Resolve-JsonBoolSetting`, upfront JSON contradiction rejection, 8-key `$forbiddenKeys` rejection, and pre-flight conflict/duplicate-4-ID validation without breaking Python CLI parsing (ROADMAP SC-5 / `PMSYNC-05` / D-14, D-15). | ✓ VERIFIED | [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1) and [local_workshop_sync.cmd](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.cmd) unchanged since `94e3a61`; fresh PS 5.1 AST parse confirms `PS_AST_ERRORS: 0`; `WR-04`/`WR-05` now permanently locked by `test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides` in [test_publish_local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_local_sync.py#L5177-L5390) (passing in 423-test HEAD gate). |
| 10 | `docs/WORKSHOP_PUBLISHING.md` documents the 4-edition local JSON template (`3846827813` / `3846828948`), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week `--promods-only` runbook, and `state/promods_published.local.json` recovery; `docs/CLI_REFERENCE.md` synchronizes 100% with live `build_parser()`, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-5 / `PMSYNC-05` / D-16). | ✓ VERIFIED | [WORKSHOP_PUBLISHING.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/WORKSHOP_PUBLISHING.md) unchanged; [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md) updated cleanly to `2.1.0` (`b892220`); re-verified `test_cli_reference_matches_live_build_parser_version_commands_and_options`, `tests/test_license_taint_gate.py`, and `ets2-realism audit taint --json` (`233 files, 0 violations`) at `10d8384`. |

**Score:** 10/10 truths verified (0 present, behavior-unverified; 0 gaps remaining; 3 end-of-phase human verification items pending)

### Advisory (New Scope, Unevidenced)

None.

### Decision Coverage

All 16 `17-CONTEXT.md` decisions (`D-01` through `D-16`) remain fully honored (`16/16` honored, `0` not honored).

### Prohibitions Review (ADR-550 D3/D4)

All 5 `must_haves.prohibitions` across `17-01-PLAN.md`–`17-05-PLAN.md` are `verification: judgment` negative checks. Every automated guard passes cleanly at `10d8384` (and `CR-01`, `WR-03`, and `WR-05` are now permanently locked by regression tests from Phase 18-02); per ADR-550 D4, all 5 remain **`unverified-prohibition — human review recommended`** until explicitly signed off by the maintainer in `17-UAT.md`:

| Plan / Req | Category | Prohibition Statement | Automated Check / Judgment Status |
| --- | --- | --- | --- |
| `17-01` (`PMSYNC-02`) | `privacy` | MUST NOT write ProMods sync state, pack inventories, item IDs, or build metadata into tracked `state/published.json`, public `CHANGELOG_{SUMMER,WINTER}.md`, or any Git-tracked file (Option C IP boundary). | ✓ Automated guards pass (`git check-ignore` `.gitignore:30`, `assert_promods_state_isolated` guarding all 4 Core allowlisted filenames, frozen `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-02` (`PMSYNC-04`) | `privacy` | MUST NOT leak local filesystem paths (such as `C:\Users\...`, `mod_dir`, or `snapshots_dir`), `.scs` archive filenames, or Windows/Steam usernames into synthesized ProMods Workshop changenotes, `error_summary`, or `state/promods_published.local.json`. | ✓ Automated guards pass & permanently locked (`test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip` + `test_promods_sync_cr01_vfs_errors_preserve_core_isolation`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-03` (`PMSYNC-03`) | `safety` | MUST NOT silently upload a degraded partial-pack (for example EU-only) ProMods Workshop build by default (`require_all_packs=True` unless explicitly overridden) or overwrite live Workshop title, description, previewfile, or visibility metadata. | ✓ Automated guards pass & permanently locked (`require_all_packs=True` default, strict 4-key VDFs, `test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-04` (`PMSYNC-03`) | `safety` | MUST NOT implicitly trigger ProMods builds or uploads from ambient `STEAM_PROMODS_SUMMER_ITEM_ID` or `STEAM_PROMODS_WINTER_ITEM_ID` environment variables during Core-only runs — ProMods sync must remain strictly opt-in via explicit scope selection. | ✓ Automated guards pass (`cli/publish_cmd.py:766-782`, launcher Core-only tests, `-IncludeProMods:$false` override test) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-05` (`PMSYNC-05`) | `safety` | MUST NOT store or accept Steam passwords, TOTP shared secrets, `config.vdf` blobs, or Steam Web API keys in `scripts/local_workshop_sync.local.json` or launcher CLI parameters. | ✓ Automated guards pass (8-key `$forbiddenKeys` + zero credential CLI flags) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `.gitignore` | Protects `state/promods_published.local.json` | ✓ VERIFIED | Line `30`; `git check-ignore -v state/promods_published.local.json` exits `0` at `10d8384`. |
| `src/ets2_realism/publish/vdf.py` | `profile: PackageProfile = "core"` on `PreparedSteamCmdUpload` & `prepare_steamcmd_upload()` | ✓ VERIFIED | Glob-safe Markdown regex update in Phase 18 (`a611c52`, `55a0fcf`, `e9d754f`) preserves all `PMSYNC-01` & `format_plain_text_changenote()` contracts; `tests/test_publish_vdf.py` & `tests/test_publish_steamcmd.py` pass. |
| `src/ets2_realism/publish/ledger.py` | Private `_VersionedEditionState(Protocol)` widening `resolve_next_package_version()` without altering `__all__` | ✓ VERIFIED | Unchanged since `94e3a61`; `ledger.__all__` untouched and sorted. |
| `src/ets2_realism/publish/promods_sync.py` | AST-pure local ProMods ledger, 3-tier snapshot resolver, `manifest.sii` restamper, changenote synthesizer, and `run_local_promods_sync()` | ✓ VERIFIED | Unchanged since `94e3a61`; AST-pure (zero `merge/` imports, RUF022 `__all__`), wired, and permanently locked by `CR-01`/`WR-01`–`WR-03` tests. |
| `src/ets2_realism/publish/local_sync.py` | 4-edition orchestrator, `LocalSyncScope`, optional `bundle_dir`/`gate_report`, pairwise 4-ID guard, ProMods rendering | ✓ VERIFIED | Unchanged since `94e3a61`; all orchestration & edge-branch tests passing. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for `LocalSyncScope` and all 19 `promods_sync` symbols | ✓ VERIFIED | Unchanged since `94e3a61`; barrel export tests passing. |
| `src/ets2_realism/cli/publish_cmd.py` | `--profile` on `steamcmd-prep`, 9 ProMods flags + `_resolve_sync_scope()` + `_build_promods_for_local_sync()` DI adapter | ✓ VERIFIED | Unchanged since `94e3a61`; `CR-01` CLI catch now permanently locked by `test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly`. |
| `scripts/local_workshop_sync.ps1` | PS 5.1 4-edition launcher with `$PSBoundParameters` precedence, `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys`, pre-flight guards | ✓ VERIFIED | Unchanged since `94e3a61`; `PS_AST_ERRORS: 0`; `WR-04`/`WR-05` permanently locked in `tests/test_publish_local_sync.py`. |
| `scripts/local_workshop_sync.cmd` | Thin `.cmd` launcher forwarding `%*` to `pwsh.exe` / PowerShell `5.1` | ✓ VERIFIED | Unchanged since `94e3a61`. |
| `docs/WORKSHOP_PUBLISHING.md` | 4-edition JSON template (`3846827813`/`3846828948`), Friday Task Scheduler & mid-week `--promods-only` runbooks, ledger recovery | ✓ VERIFIED | Unchanged since `94e3a61`; passes `tests/test_docs_sync.py` & `tests/test_license_taint_gate.py`. |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `--profile`, 9 `local-sync` flags, and `STEAM_PROMODS_*` / `ETS2_MOD_DIR` env vars | ✓ VERIFIED | Updated `1.1.0` -> `2.1.0` (`b892220`); passes `test_cli_reference_matches_live_build_parser_version_commands_and_options` at `10d8384`. |
| `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py` | Offline TDD test suites covering `PMSYNC-01`–`PMSYNC-05` plus permanent `CR-01`/`WR-01`–`WR-05` regression locks | ✓ VERIFIED | `+1,159` additive lines (`0` deletions) since `94e3a61`; all passing in 423-test HEAD gate. |

### Key Link Verification

All 17 declared `must_haves.key_links` across `17-01-PLAN.md`–`17-05-PLAN.md` remain verified wired at `10d8384`:

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/vdf.py` | `validate/workshop.py` | `prepare_steamcmd_upload()` forwards `profile=profile` to `validate_workshop_package()` | ✓ WIRED | Verified directly at [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L462-L466). |
| `publish/promods_sync.py` | `publish/vdf.py` | `prepare_steamcmd_upload(..., profile="promods")` & `format_plain_text_changenote()` | ✓ WIRED | Unchanged since `94e3a61`; `test_publish_vdf.py` & `test_publish_promods_sync.py` pass. |
| `publish/promods_sync.py` | `publish/ledger.py` | `compute_workshop_canonical_sha256()` & `resolve_next_package_version()` via `_VersionedEditionState` | ✓ WIRED | Unchanged since `94e3a61`. |
| `publish/promods_sync.py` | `registry/snapshot.py` | `resolve_promods_snapshots()` calls `verify_snapshot_file(..., checksums_path=..., expected_edition=...)` asserting `ok and checksum_verified` | ✓ WIRED | Unchanged since `94e3a61`. |
| `publish/promods_sync.py` | `sii/document.py` | `restamp_promods_manifest_version()` updates `universal/manifest.sii` via `SiiDocument.parse()` with `\` rejection & rollback (`WR-01`) | ✓ WIRED | Unchanged since `94e3a61`; locked by permanent `WR-01` unit test. |
| `publish/promods_sync.py` | `publish/steamcmd.py` | `_sync_single_promods_edition()` dispatches `cached_login` + Phase 16 `smoke_probe` via `run_steamcmd_publish()` | ✓ WIRED | Unchanged since `94e3a61`. |
| `publish/local_sync.py` | `publish/promods_sync.py` | `run_local_workshop_sync()` delegates ProMods editions to `run_local_promods_sync()` with full VFS/archive/ledger error isolation (`CR-01`/`WR-02`) | ✓ WIRED | Unchanged since `94e3a61`; locked by permanent `CR-01`/`WR-02` unit tests. |
| `publish/__init__.py` | `publish/promods_sync.py` | RUF022 3-group barrel re-exports | ✓ WIRED | Unchanged since `94e3a61`. |
| `publish/{promods_sync,local_sync}.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> merge/`) | ✓ WIRED | Passed in fresh `75 passed` run at `10d8384` (`0` violations). |
| `cli/publish_cmd.py` | `merge/promods_builder.py` | `_build_promods_for_local_sync()` wraps `build_promods_edition()` into `ProModsBuildOutput` | ✓ WIRED | Unchanged since `94e3a61`; locked by permanent `CR-01` CLI catch test. |
| `cli/publish_cmd.py` | `publish/local_sync.py` | `_handle_publish_local_sync()` forwards `sync_scope` and `promods_builder` to `run_local_workshop_sync()` | ✓ WIRED | Unchanged since `94e3a61`. |
| `cli/publish_cmd.py` | `tests/test_publish_smoke_probe.py` | Zero credential CLI flags check across all `publish` subcommands | ✓ WIRED | Passing in 423-test HEAD gate. |
| `scripts/local_workshop_sync.ps1` | `cli/publish_cmd.py` | Constructs & invokes `uv run --offline ets2-realism publish local-sync ...` with normalized lowercase enums & `-$Switch:$false` overrides (`WR-04`/`WR-05`) | ✓ WIRED | Unchanged since `94e3a61`; locked by permanent `WR-04`/`WR-05` PowerShell test. |
| `docs/CLI_REFERENCE.md` | `tests/test_docs_sync.py` | `test_cli_reference_matches_live_build_parser_version_commands_and_options` | ✓ WIRED | Passed in fresh `75 passed` run at `10d8384`. |
| `scripts/local_workshop_sync.ps1` | `tests/test_publish_local_sync.py` | `_run_pwsh_redirected` non-interactive tests & AST parser check | ✓ WIRED | `PS_AST_ERRORS: 0`; passing in 423-test HEAD gate. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/promods_sync.py` | `ResolvedProModsSnapshots.snapshots` / `snapshot_sha256s` | 3-tier dir (`--snapshots-dir` / bundle `dist/snapshots/` / `gh release download snapshots-latest`) -> `verify_snapshot_file()` -> `load_realism_snapshot()` | Yes (real verified v1 `RealismSnapshot` + constant-time SHA-256) | ✓ FLOWING |
| `publish/promods_sync.py` | `LocalProModsEditionState` & `state/promods_published.local.json` | `ProModsBuildCallback` -> `compute_workshop_canonical_sha256()` -> `resolve_next_package_version()` -> pre-upload `candidate_state` -> `run_steamcmd_publish()` confirmed `receipt.ok` -> guarded `write_local_promods_ledger()` | Yes (flows from compiled Workshop tree & confirmed SteamCMD receipt; receipt & ledger errors isolated per `WR-02`) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.promods_editions` & `promods_finalization` | `run_local_promods_sync()` return tuple -> `LocalSyncSummary` -> `serialize_local_sync_summary_bytes()` / `render_local_sync_summary_text()` | Yes (flows to stdout, `--json`, and `--out`; preserved across VFS/archive/ledger failures per `CR-01`/`WR-02`) | ✓ FLOWING |
| `scripts/local_workshop_sync.ps1` | `$uvArgs` | CLI params (incl. `-$Switch:$false`) > env vars > `ConvertFrom-Json` local config -> lowercase normalized -> `& uv @uvArgs` | Yes (real validated argv passed to `ets2-realism publish local-sync`) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Direct `94e3a61..10d8384` diff audit across all 28 `covered_files` + `pyproject.toml`/`uv.lock` | `git diff --stat 94e3a61..HEAD -- ...` & full diff on `docs/CLI_REFERENCE.md`, `src/ets2_realism/publish/vdf.py`, `pyproject.toml`, `uv.lock` | Only 4 covered files moved (`CLI_REFERENCE.md` `6` lines, `vdf.py` `7` lines, `test_publish_local_sync.py` `+448/0`, `test_publish_promods_sync.py` `+711/0`); `uv.lock` self-version only (`2` lines, 0 new deps) | ✓ PASS |
| Targeted unit, AST, glob-changenote, docs-sync, taint, `CR-01` & `WR-03` spot-check | `.\.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_publish_vdf.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py tests/test_publish_promods_sync.py tests/test_publish_local_sync.py -k "test_changenote_preserves_globs or test_cli_reference_matches or license_taint or ast_dag_isolation or ast_purity or gitignore or wr03 or cr01_catches_vfs" -q --tb=short` | `75 passed, 98 deselected in 37.15s` (exit `0`) | ✓ PASS |
| `.gitignore`, debt markers, PS 5.1 AST parse, license taint audit | `git check-ignore -v state/promods_published.local.json`; `git grep` debt scan; `[Parser]::ParseFile`; `.\.venv\Scripts\ets2-realism.exe audit taint --json` | `.gitignore:30` exit `0`; `0` debt markers (`DEBT_EXIT=1`); `PS_AST_ERRORS: 0`; `files_scanned: 233, ok: true, violation_count: 0` | ✓ PASS |
| Full 12-module regression & static checks (orchestrator-verified at current HEAD `10d8384`, including slow Windows `pwsh` launcher suite) | 12-file pytest suite + `ruff check` + `ruff format --check` + `basedpyright` | `423 passed, 0 failed`; `All checks passed!`; `173 files already formatted`; `0 errors, 0 warnings, 0 notes` | ✓ PASS |

### Probe Execution

N/A — Phase 17 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PMSYNC-01` | `17-01, 17-04` | `prepare_steamcmd_upload(..., profile="core"\|"promods")` + Offline SCS Validation (`0` err/`0` warn) + strict 4-key VDF outside `contentfolder` + `publish steamcmd-prep --profile` | ✓ SATISFIED | Truth #1 verified at `10d8384`; `test_publish_vdf.py` & `test_publish_steamcmd.py` pass. |
| `PMSYNC-02` | `17-01, 17-03` | AST-pure `publish/promods_sync.py` tracking ProMods state exclusively in gitignored `state/promods_published.local.json`, keeping `state/published.json` and `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly Core-only | ? NEEDS HUMAN (automated ✓) | Truth #2 verified (`git check-ignore`, AST purity, `IN-02` 4-file isolation, RUF022 barrel, Git allowlist); awaiting ADR-550 D4 human sign-off on `17-01` privacy prohibition. |
| `PMSYNC-03` | `17-02, 17-03, 17-04` | 4-edition `publish local-sync` via CLI-injected `ProModsBuildCallback`, pairwise-distinct 4-ID check, `require_all_packs=True`, weekly ISO-week manifest restamping + diff-gating, and independent Core-vs-ProMods failure isolation | ? NEEDS HUMAN (automated ✓) | Truths #3, #4, #5, #6 all verified & permanently regression-locked (`CR-01`, `WR-01`, `WR-02`); awaiting real local ProMods dry-run & ADR-550 D4 human sign-off on `17-03`/`17-04` safety prohibitions. |
| `PMSYNC-04` | `17-02` | 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution + leak-free plain-text ProMods changenotes (`<= 8,000` UTF-8 bytes, zero local path/username leakage) | ? NEEDS HUMAN (automated ✓) | Truths #7 & #8 verified & permanently regression-locked (`WR-03`, glob-safe `vdf.py`); awaiting ADR-550 D4 human sign-off on `17-02` privacy prohibition. |
| `PMSYNC-05` | `17-05` | PS 5.1 Windows launcher (`local_workshop_sync.ps1` / `.cmd`) + local JSON config with ProMods & strict smoke-probe settings, `$forbiddenKeys`, and synced `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` | ? NEEDS HUMAN (automated ✓) | Truths #9 & #10 verified & permanently regression-locked (`WR-04`, `WR-05`, `2.1.0` `CLI_REFERENCE.md` sync); awaiting ADR-550 D4 sign-off on `17-05` secret prohibition & Task Scheduler ergonomics check. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 17:** None (`PMSYNC-01` through `PMSYNC-05` are all claimed across Plans `17-01`–`17-05`).

### Anti-Patterns Found

None. *(The prior non-blocking `ℹ️ Info` note requesting permanent unit tests for `CR-01` and `WR-01`–`WR-05` was closed by Phase 18-02 commits `37448ab` and `845e938`. Zero blockers, zero warnings, zero `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` debt markers, zero stub implementations, zero license-taint violations, and `0` open security threats across all Phase 17 files.)*

### Human Verification Required

All automated checks, review fixes (`8/8`), permanent regression locks (`CR-01`, `WR-01`–`WR-05`), ASVS Level 2 security threats (`16/16`), Nyquist validation (`10/10` tasks green), and API coverage gates are verified green at HEAD `10d8384`. The following 3 end-of-phase human verification items remain before flipping Phase 17 to `passed`:

### 1. Real Local ProMods Dry-Run (`-ProModsOnly -DryRun`)

**Test:** Run `scripts\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real local `<Documents>\Euro Truck Simulator 2\mod` ProMods archives (`EU + TGS + ME + MA`).
**Expected:** Downloads `snapshots-latest` verified fail-closed via `SHA256SUMS.txt`, builds ProMods Summer & Winter locally (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings), emits leak-free plain-text changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean.
**Why human:** Requires the maintainer's real local ProMods `.scs` archives and authenticated `gh` CLI (cannot run inside offline CI/sandbox per Option C IP boundary and `17-VALIDATION.md` Manual-Only table).

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`17-01`–`17-05`)

**Test:** Explicitly review and confirm all 5 judgment-tier prohibitions (`17-01` Option C public Git IP boundary; `17-02` zero local path, spaced Windows/POSIX path, `.scs`/`.zip` archive name, or username leakage; `17-03` `require_all_packs=True` safety default & strict 4-key VDF metadata preservation; `17-04` strictly opt-in ambient `STEAM_PROMODS_*` env vars; `17-05` zero stored secrets in local JSON/launcher).
**Expected:** Maintainer explicitly records sign-off on all 5 prohibitions in `17-UAT.md`.
**Why human:** ADR-550 D4 requires explicit human resolution per `verification: judgment` prohibition; `17-UAT.md` confirmed the 17 automated deliverables but has not yet recorded explicit sign-off on these 5 prohibitions.

### 3. Windows Task Scheduler & `cached_login` Operational Ergonomics

**Test:** Confirm `docs/WORKSHOP_PUBLISHING.md` Task Scheduler snippet (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`, ~`07:00 UTC` Friday) and interactive `steamcmd.exe +login <user> +quit` session recovery match the maintainer's workstation workflow.
**Expected:** Scheduled/double-click invocation aligns with local timezone and SteamCMD cached-login expiry recovery.
**Why human:** Host-specific Windows Task Scheduler and SteamCMD cached session behavior cannot be tested offline (`17-05-PLAN.md` flagged assumption).

### Gaps Summary

Zero automated or code gaps remain after stale-digest re-verification at HEAD `10d8384` (`10/10` truths verified, `17/17` key links wired, `16/16` context decisions honored, `16/16` ASVS Level 2 security threats closed, `8/8` review findings fixed and permanently regression-locked by Phase 18-02, `0` regressions, `0` blockers, `0` anti-patterns). Frontmatter `status` and body `**Status:**` are now aligned at `human_needed` pending sign-off on the 3 end-of-phase human verification items in `17-UAT.md` via `/gsd-verify-work 17`.

---

_Verified: 2026-12-29T20:24:00Z_
_Verifier: the agent (gsd-verifier)_
