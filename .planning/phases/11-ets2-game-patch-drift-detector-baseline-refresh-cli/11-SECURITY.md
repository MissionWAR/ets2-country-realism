---
phase: "11"
slug: "ets2-game-patch-drift-detector-baseline-refresh-cli"
status: secured
threats_open: 0
threats_closed: 15
asvs_level: 2
block_on: medium
created: "2026-12-13"
---

# Phase 11 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail (ASVS Level 2, `block_on: medium`).

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Local SCS archive -> `probe_dlc_archives()` | Untrusted/future `.scs` binary containers (HashFS v2, ZIP, `AEM!`, `3nK\x01`, unknown compression nibbles) cross into clean-room metadata extraction | Binary `.scs` headers, tables, directory listings, sign-board `.sii` payloads |
| Caller/CLI path input -> `write_baseline_bundle()`, `extract_baseline()`, & `resolve_refresh_out_dir()` | User-supplied or auto-resolved `--out-dir` and `--raw-cache-dir` paths cross into filesystem creation/writes near installed packages (`site-packages`, `_ets2_realism_data`) and the Git checkout | Host filesystem paths, clean-room baseline JSONs, optional external raw `.sii`/`.sui` cache |
| Generated/third-party `.sui` & `.sii` package inputs -> `validate/invariants.py` | Candidate `CountryDataModel` and `SpeedLimitsFile` data parsed from built Core/ProMods/Combo packages cross into offline realism invariant enforcement | Country identity, `leftside_traffic`/`imperial_units`, axle limits, speed limits |
| Local baseline directory JSONs -> `load_baseline_bundle()` | Untrusted or manually edited `--baseline-dir` / `--candidate-baseline-dir` files cross into clean-room Pydantic bundle deserialization and diffing | 5 canonical baseline JSON files and manifest SHA-256 digests |
| Parsed SCS archive metadata & CLI diagnostics -> `render_baseline_diff_markdown()` & `--markdown` | Strings originating from `.sii`/`.sui` files, `dlc_*.scs` filenames, and `validate_law_registry()` diagnostics cross into shared Markdown/JSON reports | Untrusted SCS strings, DLC names, sanitized relative paths |
| Staged candidate JSONs & `_run_verify_build_smoke()` -> `refresh_baseline_bundle()` commit | Uncommitted candidate baseline bundles cross into Summer/Winter SII/totem compilation and Offline SCS Workshop Validation before atomic `os.replace()` commit | Candidate baseline JSONs, built Workshop/ZIP packages, validation reports |
| Live `build_parser()` & domain modules -> `docs/CLI_REFERENCE.md` & `tests/test_cli_scaffold.py` | New CLI commands and `baseline/` subpackage additions cross architectural AST DAG isolation walls and public CLI documentation contracts | Module import graphs, `cli_pkg.resolve_bundled_path` seams, CLI flag schemas |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-11-01 | Tampering | `probe_dlc_archives()` & `_assert_readable_dlc_archive()` (`src/ets2_realism/baseline/extractor.py`) | high | mitigate | Inspects `ProtectedArchiveStub` and `dlc_arc.diagnostics` immediately after open, `list_paths()`, and fuel-board `read_bytes()` (`extractor.py:193-304`), raising `ProtectedPayloadError`, `UnsupportedCompressionError`, and `ValueError` while ignoring only benign `unsupported_metadata`; inherits bounded decompression caps (`vfs/hashfs.py:31-67`); includes WR-04 3-part `.sii` fragment detection. Verified by `tests/test_baseline_extractor.py:969-1243`. | closed |
| T-11-02 | Tampering | `assert_safe_baseline_out_dir()` & `write_baseline_bundle()` (`src/ets2_realism/baseline/extractor.py`) | high | mitigate | Case-insensitively rejects `_ets2_realism_data`, `site-packages`, and `dist-packages` across both raw and resolved path segments, installed `ets2_realism` package tree, and direct `Path` + namespace `MultiplexedPath._paths` (IN-01) from `importlib.resources.files("_ets2_realism_data")` prior to `mkdir()` (`extractor.py:79-85,620-677`). Verified by `tests/test_baseline_extractor.py:1245-1324`. | closed |
| T-11-03 | Information Disclosure | `extract_baseline()` `raw_cache_dir` guard (`src/ets2_realism/baseline/extractor.py`) | high | mitigate | Rejects `raw_cache_dir` inside both `find_repo_root()` and `find_repo_root(resolved_cache)` (WR-05) before opening any archive (`extractor.py:365-374`), plus path-traversal containment in `_write_raw_cache_entry()` (`extractor.py:131-139`). Verified by `tests/test_baseline_extractor.py:1326-1384`. | closed |
| T-11-04 | Tampering | `_check_country_identity_and_laws()` (`src/ets2_realism/validate/invariants.py`) | high | mitigate | Enforces strict `bool \| None` parity against `BaselineCountry` for `imperial_units` (`ETS2R-INV-IDENTITY`) and `leftside_traffic` (`ETS2R-INV-LEFTSIDE`) with zero hardcoded `slug == "uk"` logic (`invariants.py:178-193`). Verified by `tests/test_validate_invariants.py:702-792`. | closed |
| T-11-05 | Tampering | `_violates_iceland_axle_floor()`, `_check_country_identity_and_laws()`, & `validate_promods_realism_invariants()` (`src/ets2_realism/validate/invariants.py`) | medium | mitigate | Shared non-downgrade 5-axle 60t floor (`len(axles) < 5` or any `axles[idx] < _ICELAND_AXLES[idx]`) enforced in both Core and ProMods profiles alongside monotonic/baseline `ETS2R-INV-AXLE` checks (`invariants.py:32,101-105,221-253,1058-1093`). Verified by `tests/test_validate_invariants.py:855-949`. | closed |
| T-11-06 | Tampering | `load_baseline_bundle()` (`src/ets2_realism/baseline/diff.py`) | high | mitigate | Enforces directory and 5-file presence, rejects UTF-8 BOM (`\xef\xbb\xbf`), CR/CRLF (`\r`), and invalid UTF-8 prior to JSON parsing, validates all 5 strict Pydantic schemas, and requires mandatory SHA-256 parity against `manifest.file_sha256s` for all 4 payload files with no missing-key bypass (WR-01) (`diff.py:219-265`). Verified by `tests/test_baseline_diff_refresh.py:704-791`. | closed |
| T-11-07 | Information Disclosure | `BaselineDiffReport` & `render_baseline_diff_markdown()` (`src/ets2_realism/baseline/diff.py`) | medium | mitigate | Uses strict frozen Pydantic v2 models (`extra="forbid"`), omits all volatile timestamps and host filesystem paths, and escapes `\|` and CR/LF via `_escape_md_cell()` into deterministic LF-only Markdown (`diff.py:168-216,1228-1295`). Verified by `tests/test_baseline_diff_refresh.py:1557-1638`. | closed |
| T-11-08 | Tampering | `resolve_refresh_out_dir()` & `refresh_baseline_bundle()` (`src/ets2_realism/baseline/refresh.py`) | high | mitigate | Resolves omitted `--out-dir` exclusively via `find_repo_root() / DEFAULT_BASELINE_REL` (failing fast outside a checkout), enforces `assert_safe_baseline_out_dir()`, and rejects existing regular-file targets (IN-03) before opening any game archive (`refresh.py:71-86,99`). Verified by `tests/test_baseline_diff_refresh.py:1758-1800,2758-2815`. | closed |
| T-11-09 | Tampering | Sibling staging, `verify_build_fn`, & `os.replace()` commit (`src/ets2_realism/baseline/refresh.py`) | high | mitigate | Allocates unique sibling temp dir (`tempfile.mkdtemp(dir=target.parent, prefix=STAGING_DIR_PREFIX)` or system temp for `dry_run`), runs pre-commit `verify_baseline_bundle()` and optional `verify_build_fn(staging_dir)` before mutating `target`, swaps the 4 payload JSONs first and `manifest.json` strictly last via `os.replace()`, runs post-commit `verify_baseline_bundle()`, and cleans up `staging_dir` unconditionally in `finally:` (`refresh.py:146-201`). Verified by `tests/test_baseline_diff_refresh.py:1802-2003`. | closed |
| T-11-10 | Information Disclosure | Clean-room extraction boundary (`src/ets2_realism/baseline/refresh.py`) | medium | mitigate | Omits `raw_cache_dir` completely from `refresh_baseline_bundle()` and enforces pre/post-commit `verify_baseline_bundle()` rejection of prohibited `.sii`/`.sui` files, UTF-8 BOM, and CR/CRLF (`refresh.py:89-102,155,183`, `extractor.py:688-715`). Verified by `tests/test_baseline_diff_refresh.py:1994-2003,2682-2684`. | closed |
| T-11-11 | Tampering | `_handle_baseline_diff()` & `_handle_baseline_refresh()` (`src/ets2_realism/cli/baseline_cmd.py`) | high | mitigate | Rejects simultaneous `--game-dir` and `--candidate-baseline-dir` with exit `1`, omits `--raw-cache-dir` from `baseline refresh`, calls `resolve_refresh_out_dir()` prior to archive extraction, fails closed (exit `1`) on `ProtectedPayloadError`/`UnsupportedCompressionError`/`ValidationError`/`ValueError`/`OSError`, and enforces exit `2` on `--fail-on-drift` for `BREAKING`, `ACTION_REQUIRED`, or `--check-registry` issues (`baseline_cmd.py:612-686,696-726,834-870`). Verified by `tests/test_baseline_diff_refresh.py:2221-2430,2674-2815`. | closed |
| T-11-12 | Tampering | `_run_verify_build_smoke()` (`src/ets2_realism/cli/baseline_cmd.py`) | high | mitigate | Compiles both Summer and Winter Core editions inside an isolated `tempfile.TemporaryDirectory` against `staged_baseline_dir` and validates both `validate_workshop_package(..., profile="core")` and `validate_local_zip(..., profile="core")` before any commit swap, raising `ValueError` on any error so `out_dir` remains untouched (`baseline_cmd.py:76,420-474,704`). Verified by `tests/test_baseline_diff_refresh.py:2817-2918`. | closed |
| T-11-13 | Information Disclosure | `--markdown` export & `_run_registry_readiness_check()` temp-dir adapter (`src/ets2_realism/cli/baseline_cmd.py`) | medium | mitigate | Atomically writes UTF-8 no-BOM LF `--markdown` via `_write_bytes_atomic()` (`_common.py:46-64`), sanitizes host/temp/resolved/POSIX paths deterministically longest-first including `resolved_mappings.parent` (WR-02, `baseline_cmd.py:119-129,259-283`), and materializes live candidate bundles strictly in a self-cleaning `tempfile.TemporaryDirectory` (`baseline_cmd.py:266-280`). Verified by `tests/test_baseline_diff_refresh.py:2273-2329,2572-2650`. | closed |
| T-11-14 | Elevation of Privilege | `baseline/` AST DAG wall (`tests/test_cli_scaffold.py`) & parser-sync contract (`docs/CLI_REFERENCE.md`) | medium | mitigate | Permanently enforces `"baseline"` AST DAG wall forbidding upward/CLI/online imports (`test_cli_scaffold.py:703-706`), verifies live `cli_pkg.resolve_bundled_path` seam on `baseline diff` and `--check-registry` (`test_cli_scaffold.py:263-290`), and enforces 100% `docs/CLI_REFERENCE.md` parser parity (`tests/test_docs_sync.py:290-334`). | closed |
| T-11-SC | Tampering | `pyproject.toml` / `uv.lock` package installs | low | accept | Zero new PyPI packages installed in Phase 11 (`git diff 766e0e0..HEAD -- pyproject.toml uv.lock` empty; stdlib + existing Pydantic v2 only); continuously audited by `tests/test_cli_scaffold.py:487-536` (`test_zero_gpl_dependencies_in_lockfile_and_metadata`). Logged in Accepted Risks Log below. | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above `block_on: medium` count toward `threats_open`*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-11-01 | T-11-SC | Phase 11 introduces zero new PyPI dependencies (`pyproject.toml` and `uv.lock` are unchanged from pre-Phase-11 baseline `766e0e0`); all new modules use Python 3.12 stdlib and already-locked Pydantic v2 only, and all locked packages remain continuously audited for permissive non-copyleft licenses by `test_zero_gpl_dependencies_in_lockfile_and_metadata`. | Phase 11 Plan / Security Auditor | 2026-12-13 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-13 | 15 | 15 | 0 | gsd-security-auditor (ASVS L2, `block_on: medium`) |

### Verification Evidence Summary
- **Offline Security & Contract Pytest Gate:** `uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_validate_invariants.py tests/test_baseline_diff_refresh.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` — **88 passed, 1 deselected**
- **License-Taint Audit:** `uv run --offline ets2-realism audit taint` — **PASSED (`files_scanned=233, snapshots=0, packages=0, violations=0`)**
- **Supply Chain & Committed Baseline Immutability:** `git diff 766e0e0ded3a82071a5c3d8edd6fa4c9b434c44c..HEAD --stat -- pyproject.toml uv.lock data/baselines/ets2_1.62_def` — **empty**
- **Unregistered Threat Flags (SUMMARY.md):** none

---

## Sign-Off

- [x] All threats have a disposition (14 `mitigate`, 1 `accept`)
- [x] Accepted risks documented in Accepted Risks Log (`AR-11-01` -> `T-11-SC`)
- [x] `threats_open: 0` confirmed (`15/15` closed at ASVS Level 2)
- [x] `status: secured` set in frontmatter

**Approval:** verified 2026-12-13
