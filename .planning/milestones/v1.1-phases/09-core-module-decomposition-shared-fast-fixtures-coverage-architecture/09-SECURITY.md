---
phase: "09"
slug: "core-module-decomposition-shared-fast-fixtures-coverage-architecture"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
block_on: medium
created: "2026-12-07"
---

# Phase 09 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Untrusted Workshop directory / ZIP / `.scs` archive -> `validate/{workshop,_contents,_manifest}.py` | External user or map-mod archives cross into archive inspection, symlink/junction checks, JPEG decoding, SII lexing, and license-taint scanning. | Untrusted archive entries, filesystem links, binary icons, UTF-8 text & SII/SUI payloads |
| User load-order inputs + third-party map archives -> `merge/compose.py` -> output filesystem (`out_dir`) | Untrusted map archives and user CLI output paths cross into SII patching, ZIP staging, validation, and atomic file replacement. | CLI output paths, third-party map archive SII fragments, staged `.scs` & JSON reports |
| Shared session temp artifacts (`tmp_path_factory`) -> multiple independent test modules | Shared read-only Workshop trees and local ZIPs cross between validator, invariant, taint, and package tests within one pytest process. | Session-scoped Workshop directories, `manifest.sii`, and local ZIP artifacts |
| CLI argv & env vars -> `src/ets2_realism/cli/*` -> domain pipelines & stderr output | Untrusted user flags, file paths, API keys in network exception strings, and wheel packaging inputs cross into argument parsing, file writes, domain handlers, and stderr reporting. | CLI flags, file paths, environment secrets (`TANKERKOENIG_API_KEY` / query tokens), stderr diagnostics |
| Shared session fixtures (`tests/conftest.py`) -> 4 migrated security/validator test modules | Validator, invariant, taint, and package-determinism tests read from shared session-built editions and clone before negative mutation tests. | Read-only session editions & cloned temp test workspaces |
| Shared session/module fixtures -> ledger, release, ProMods, and combo-composer tests | Read-only fixtures cross between tests that verify canonical SHA-256 tamper detection, junction rejection, ProMods builds, and combo patch validation. | Read-only synthetic ProMods/combo ZIP fixtures & cloned mutation workspaces |
| `uv.lock` + installed wheel metadata + repository Python AST -> `tests/test_cli_scaffold.py` compliance gates | Third-party dependency metadata and internal module imports cross into automated license-compliance and clean-room isolation enforcement. | Lockfile package entries, installed distribution metadata headers, Python AST import graphs |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-09-01 | Tampering | `validate/workshop.py`, `validate/_contents.py` (`_is_unsafe_root_link`, `_has_unsafe_raw_path`, `_inspect_raw_zip`) | high | mitigate | Verified at L2: `_is_dir_junction` / `_is_unsafe_root_link` (`validate/workshop.py:85-97`) enforced before read/mount on `versions.sii` (`:194,204`), declared package targets (`:276-277,291,304,320,331`), and extraneous root entries (`:395`); `_inspect_raw_zip()` (`:100-184`) runs prior to `ZipArchive()` in `_validate_declared_package_target()` (`:338`) and `validate_local_zip()` (`:527`) calling `_has_unsafe_raw_path()` (`:138`) + canonical/duplicate checks (`:148-171`); `_has_unsafe_raw_path()` (`validate/_contents.py:165-177`) guards every `archive.list_paths()` entry (`:499`); root filename guard in `_validate_manifest_asset_ref()` (`validate/_manifest.py:499`). | closed |
| T-09-02 | Denial of Service | `validate/_manifest.py`, `validate/workshop.py` (`_validate_icon_bytes`, `_validate_utf8_lf_text`, `_inspect_raw_zip`) | medium | mitigate | Verified at L2: `MAX_ICON_BYTES = 1_048_576`, `MAX_DESCRIPTION_BYTES = 1_048_576`, `MAX_ICON_PIXELS = 4_000_000` (`validate/_manifest.py:58-60`); `_validate_icon_bytes()` (`:189-276`) checks byte size first (`:195`), catches `Image.DecompressionBombError` on open (`:221`) and verify/load (`:273`), and enforces `MAX_ICON_PIXELS` before full decode (`:238`); `_validate_utf8_lf_text()` (`:157-186`) enforces `max_bytes` before UTF-8 decode (`:165`) on `description_file` (`_manifest.py:583`) and localized `.txt` (`_contents.py:574`); `_inspect_raw_zip()` (`workshop.py:172-183`) rejects `flag_bits & 0x41` and unsupported compression methods before `ZipArchive` mount across Workshop and local ZIP paths. | closed |
| T-09-03 | Tampering / Repudiation | `validate/_manifest.py`, `validate/_contents.py` (`_parse_and_record_sii_hygiene`, `check_license_taint_bytes`) | high | mitigate | Verified at L2: `check_license_taint_bytes()` runs on raw bytes strictly before `_parse_and_record_sii_hygiene()` / `_validate_utf8_lf_text()` on `versions.sii` (`workshop.py:221-227`), `manifest.sii` (`_manifest.py:545-552`), `description_file` (`_manifest.py:581-583`) + localized `.txt` (`_contents.py:573-574`), and every `.sii`/`.sui` entry (`_contents.py:298-307`); `_parse_and_record_sii_hygiene()` (`_manifest.py:119-154`) checks `detect_3nk` (`00004`, `:127-129`), `_detect_unsupported_binary_magic` (`00007`, `:131-134`), `SiiEncodingError` (`00004`, `:136-140`), and maps `doc.all_diagnostics` (`:142-153`, including BOM/CRLF `input_diagnostics` in `sii/document.py:52,87-89`) before short-circuiting on `doc is None` (`_contents.py:328,350,373,390,408`). | closed |
| T-09-04 | Tampering / Elevation of Privilege | `merge/compose.py` (`_prepare_compose_context`, `_stage_validate_and_emit_combo_scs`) | high | mitigate | Verified at L2: Stage 1 `_prepare_compose_context()` (`merge/compose.py:302-303`) enforces `assert_out_dir_not_tracked(effective_out_dir, repo_root=repo_root)` whenever `not dry_run` prior to VFS mounting or writes; Stages 3-4 call `validate_rel_path()` on every archive entry (`:544,571,630,645,651,655,663`); Stage 5 `_stage_validate_and_emit_combo_scs()` (`:681-683`) enforces `ensure_contained(final_path, ctx.effective_out_dir)` before `mkdir`, temp file creation, and `os.replace()`. | closed |
| T-09-05 | Tampering | `merge/compose.py` (`_stage_validate_and_emit_combo_scs`, `_write_report_json`) | medium | mitigate | Verified at L2: Stage 5 `_stage_validate_and_emit_combo_scs()` (`merge/compose.py:685-712`) stages into same-directory `NamedTemporaryFile` (`:687-694`), hard-gates through `validate_local_zip(staged_path, baseline_dir=ctx.resolved_baseline_dir, profile="combo")` (`:695-706`) before atomic `os.replace(staged_path, final_path)` (`:707`), and unlinks `staged_path.unlink(missing_ok=True)` in `except BaseException:` (`:708-712`); `_write_report_json()` (`:195-216`) uses identical same-dir temp staging + `os.replace()` + `except BaseException:` unlink cleanup. | closed |
| T-09-06 | Tampering | `tests/conftest.py`, `tests/_fixtures.py` (`session_core_editions`, `session_minimal_workshop_summer`) | medium | mitigate | Verified at L2: `tests/_fixtures.py:93-128` pairs `compute_workshop_canonical_sha256()` with raw `universal/manifest.sii` SHA-256 (`snapshot_workshop_integrity`), adds `local_zip_path` SHA-256 (`snapshot_edition_integrity`), and validates container + digest equality (`assert_editions_unmutated`); `tests/conftest.py:89-92` (`session_core_editions`) and `:109-115` (`session_minimal_workshop_summer`) enforce teardown checks; `tests/test_session_fixtures.py:99-135,166-187` verifies detection of content edits, `package_version`-only `manifest.sii` edits, and mapping mutations. | closed |
| T-09-07 | Information Disclosure | `.gitignore`, `pyproject.toml` | low | mitigate | Verified at L2: `.gitignore:7-8` ignores `.coverage` and `.coverage.*`; `pyproject.toml:82` keeps `[tool.pytest.ini_options].addopts` free of `--cov` while `[tool.coverage.run]` / `[tool.coverage.report]` (`pyproject.toml:89-103`) configure opt-in `sysmon` coverage. | closed |
| T-09-08 | Information Disclosure | `cli/audit_cmd.py`, `cli/_legacy.py` (`_legacy.py` removed in 09-07) | high | mitigate | Verified at L2: `src/ets2_realism/cli/audit_cmd.py:83-85` applies `redact_url_secrets(str(exc))` on all caught error branches printing to stderr; temporary `cli/_legacy.py` and monolithic `cli.py` confirmed deleted on disk; fetch error redaction preserved in `cli/fetch_cmd.py:69-71` (verified by `tests/test_fetch_fx.py:591-599`). | closed |
| T-09-09 | Tampering | `cli/__init__.py`, `cli/_common.py`, `cli/audit_cmd.py`, `cli/vfs_cmd.py`, `cli/baseline_cmd.py` | high | mitigate | Verified at L2: `src/ets2_realism/cli/audit_cmd.py:18-24` is the sole importer of `ets2_realism.audit` outside `src/ets2_realism/audit/`; `cli/__init__.py:11` imports only `register_audit_parser` from `audit_cmd.py`; zero `ets2_realism.audit` imports in all other `cli/*.py` modules; permanently enforced by intra-`cli/` AST quarantine wall in `tests/test_cli_scaffold.py:547-569`. | closed |
| T-09-10 | Tampering | `cli/_common.py`, `cli/audit_cmd.py` | medium | mitigate | Verified at L2: `src/ets2_realism/cli/_common.py:45-63` preserves `_write_bytes_atomic()` (same-dir `NamedTemporaryFile` + `os.replace()` + `unlink()` on `BaseException`); `_common.py:33-42` preserves `_parse_iso_date_arg()` with ISO roundtrip validation; `cli/audit_cmd.py:52-54` enforces finite positive `--timeout` before audit execution. | closed |
| T-09-11 | Repudiation | `tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`, `tests/test_package_builder.py` | medium | mitigate | Verified at L2: AST check confirmed all 25 tests injecting `session_minimal_workshop_summer` in `tests/test_validate_workshop.py` (L213..L1559) are strictly `baseline_dir=None` negative SCS tests cloning via `clone_workshop()`; `tests/test_validate_invariants.py:26,47-100` clones before mutation; `tests/test_license_taint_gate.py:63-109` preserves 4-package `scan_repo_and_artifacts_for_taint()` plus Workshop dir and local ZIP `scan_package_for_taint()`; `tests/test_package_builder.py:164-188` rebuilds independent leg 2 with matching `package_version` for byte-determinism; teardown guards active in `tests/conftest.py:89-92,109-115`. | closed |
| T-09-12 | Tampering | `tests/test_publish_ledger.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py` | medium | mitigate | Verified at L2: `tests/test_promods_builder.py:378-399` guards module-scoped `synthetic_promods_mod_dir` with `_snapshot_dir_digests` teardown SHA-256 checks and copies into function-scoped `tmp_path` (`:527-530`) before mutations; `tests/test_publish_ledger.py:93-110` clones via `clone_workshop()` before single-byte mutations (`:158-170` only monkeypatches `Path.is_junction` read-only); `tests/test_compose_local.py:479-491` guards `synthetic_combo_fixture` with `_snapshot_tree_digests` teardown SHA-256 checks while keeping `no_totems=False` on primary E2E (`:494`) and hardcoded-totem (`:678`) tests. | closed |
| T-09-13 | Repudiation | `tests/test_cli_scaffold.py` (`test_zero_gpl_dependencies_in_lockfile_and_metadata`, `_COPYLEFT_LICENSE_RE`) | high | mitigate | Verified at L2: `tests/test_cli_scaffold.py:22-26` defines `_COPYLEFT_LICENSE_RE` matching `(?:A|L)?GPL(?:v?\d|(?![A-Za-z0-9]))` and `GNU ... General Public License` (case-insensitive); `:245-286` unit-tests 17 copyleft and 10 permissive samples; `:289-337` audits all 32 `[[package]]` entries in `uv.lock` across `License-Expression`, `License`, and `License ::` `Classifier` headers, rejects empty metadata (`:331`), and fails if any direct runtime dep in `[project].dependencies` is missing (`:317,337`). | closed |
| T-09-14 | Elevation of Privilege | `tests/test_cli_scaffold.py` (`_scan_file_forbidden_imports`, dynamic AST DAG walls) | high | mitigate | Verified at L2: `tests/test_cli_scaffold.py:387-432` (`_scan_file_forbidden_imports`) inspects `ast.Import`, absolute `ast.ImportFrom`, `from ets2_realism import <subpkg>`, and relative `node.level > 0` imports; `:453-570` dynamically discovers all subpackages via `src_root.iterdir()` (`:458-462`) and enforces 6 offline walls (`:466-485`), `audit/` outbound wall (`:488-497`), universal `audit/` quarantine (`:501-521`), top-of-DAG `cli/` wall (`:525-543`), and intra-`cli/` `audit_cmd.py`-only quarantine with positive scanner sanity check (`:547-569`); `paths.py` stdlib-only leaf enforced at `:572-596`. | closed |
| T-09-15 | Information Disclosure | `cli/fetch_cmd.py` | high | mitigate | Verified at L2: `src/ets2_realism/cli/fetch_cmd.py:69-71` wraps caught `(OSError, ValueError, ValidationError)` stderr output in `redact_url_secrets(str(exc))`; verified by `tests/test_fetch_fx.py:591-599`. | closed |
| T-09-16 | Tampering | `cli/fetch_cmd.py`, `cli/package_cmd.py`, `cli/compose_cmd.py`, `cli/registry_cmd.py`, `cli/validate_cmd.py`, `cli/publish_cmd.py` | medium | mitigate | Verified at L2: `cli/fetch_cmd.py:40-52` enforces finite positive `--timeout` and `--max-workers` `1..16` (`MAX_FETCH_WORKERS` in `fetch/http.py:24`) with zero `resolve_bundled_path` imports/calls (`LO-01` lazy baseline invariant); `--snapshot` + `--anchor-year` mutual exclusion enforced at domain boundaries in `merge/compose.py:288-292` (called by `cli/compose_cmd.py:58-94`) and `merge/promods_builder.py:175-179,489-493` (called by `cli/package_cmd.py:104-138`); zero `ets2_realism.audit` imports across all 6 domain command modules (`tests/test_cli_scaffold.py:559-569`). | closed |
| T-09-SC | Tampering | npm/pip/cargo installs (`pyproject.toml`, `uv.lock`) | high | mitigate | Verified at L2: `git diff dcf7cd1187d2fd457f457e0e2bd91653bfa66cff..HEAD -- pyproject.toml uv.lock` confirms `uv.lock` (32 locked packages) has zero changes and `pyproject.toml` `[project].dependencies` (`:12-18`) and `[dependency-groups].dev` (`:28-36`) are untouched (only `[tool.coverage.*]` added at `:89-103`); all 32 locked packages verified GPL-free by `tests/test_cli_scaffold.py::test_zero_gpl_dependencies_in_lockfile_and_metadata`. | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Unregistered Flags

None. (Zero `## Threat Flags` entries across `09-01-SUMMARY.md` through `09-08-SUMMARY.md`.)

---

## Accepted Risks Log

No accepted risks.

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-07 | 17 | 17 | 0 | gsd-security-auditor (ASVS L2) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-07
