---
phase: "12"
slug: "real-world-summer-winter-coach-bus-speed-limits-audit"
status: secured
threats_open: 0
threats_closed: 17
asvs_level: 2
block_on: medium
created: "2026-12-19"
---

# Phase 12 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail (ASVS Level 2, `block_on: medium`).

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| External national/EU statutory texts -> `data/laws/countries/*.json` & `data/laws/speed_audit_allowlist.json` | Primary legislative research and statutory rationales enter the clean-room `CC BY 4.0` data registry consumed by Core, ProMods, and Combo builds | Country speed-limit tables (`car`, `truck`, `bus`), primary government URLs (`sources[]`), `statutory_notes[]`, allowlist `statutory_rationale` strings |
| `data/laws/` -> `registry/loader.py`, `package/synthesize.py`, `merge/promods_builder.py`, & `_ets2_realism_data` wheel | All 225 country law records and `speed_audit_allowlist.json` cross into `RealismSnapshot` v1 construction, `speed_limits.sii` synthesis, ProMods builds, and the `240`-file standalone wheel bundle | Canonical UTF-8 no-BOM LF sorted JSON payloads, synthesized `.sii` lane blocks (`slow_road`, `uncommon`, `train`, `tram`) |
| External `westnordost` JSON, Overpass API, & Taginfo v4 payloads -> `src/ets2_realism/audit/` | Untrusted third-party OSM rule files, conditional tags, and Overpass highway strings enter the quarantined read-only drift auditor and render into shared CI Markdown/JSON reports | Untrusted OSM maxspeed/conditional strings, ISO-2 query codes, Taginfo keys, Overpass modal tag counts |
| Quarantined `src/ets2_realism/audit/` <-> pipeline subpackages (`package/`, `publish/`, `merge/`, `validate/`, `registry/`) & `data/laws/` | Strict AST DAG isolation boundary ensuring OSM/ODbL audit code is reachable solely via `src/ets2_realism/cli/audit_cmd.py` and never leaks into `CC BY 4.0` build artifacts or law registries | Module import graphs, read-only audit reports |
| Canonical law/snapshot metadata -> Workshop `description.txt`, `CHANGELOG_*.md`, `docs/USER_GUIDE.md`, & `README.md` | User-facing release prose and Workshop packaging text published under `MIT` / `CC BY 4.0` must stay deterministic, link-safe, free of volatile timestamps, and free of non-`CC BY 4.0` taint markers | Rendered UTF-8 no-BOM LF metadata bytes, diff blockquotes, Markdown docs and GFM `#anchor` links |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-12-01 | Repudiation | `data/laws/countries/{de,ee,fi,gb,ro}.json` (`sources`, `statutory_notes`) | high | mitigate | Cites strictly primary HTTPS EU/national portals and statutes (`CC BY 4.0` clean-room provenance; zero wiki or copyleft markers). Continuously enforced by `scan_repo_and_artifacts_for_taint()` (`src/ets2_realism/audit/taint.py:16-30`), `tests/test_license_taint_gate.py:55-64,264-292`, and `uv run --offline ets2-realism audit taint --json` (`files_scanned=233, violation_count=0`). | closed |
| T-12-02 | Tampering | `data/laws/countries/{de,ee,fi,gb,ro}.json` (`bus` speed tables, `ee.json` `urban_limit`, `ro.json` `slow_road`/`uncommon`) | medium | mitigate | All 5 headline Vanilla+DLC files serialize byte-identically via `serialize_registry_json_bytes()` and pass `validate_law_registry()` (225 countries); `GB` `60 mph` motorway pinned (`tests/test_registry_contracts.py:356-360`), `EE` Summer `motorway.urban_limit == 90`, `FI` `motorway.urban_limit == 80`, `RO` `slow_road: 30` & `uncommon: [false, false, false, true]`, unlimited `DE` `car == 0`, `bus <= car`, `winter <= summer`, and `bus.max_limit == bus.limit` enforced in `tests/test_coach_speed_limits.py:114-165,303-598` (tightened by `WR-03` `0 == unlimited` sentinel guards). | closed |
| T-12-03 | Tampering | `data/laws/countries/al.json` (`sources`) & canonical JSON serialization across all 13 expansion files | low | mitigate | Replaced `al.json`'s secondary wiki URL with official primary portal `https://qbz.gov.al/` (`data/laws/countries/al.json:13-16`); verified canonical `serialize_registry_json_bytes()` UTF-8 no-BOM LF sorted-key byte parity across all 13 expansion files (`al,be,cz,dk,es,gr,lv,me,mk,nl,se,sk,xk`). | closed |
| T-12-04 | Repudiation / Compliance | `data/laws/countries/{ad,by,cy,ge,ie,md,ua}.json` (`sources[]`, `statutory_notes[]`) | high | mitigate | Cites strictly primary HTTPS national/EU portals (`consellgeneral.ad`, `mobilitat.ad`, `pravo.by`, `gov.cy`, `transport.ec.europa.eu`, `matsne.gov.ge`, `rsa.ie`, `legis.md`, `zakon.rada.gov.ua`; verified zero wiki URLs). Enforced by `tests/test_license_taint_gate.py:264-292` and `ets2-realism audit taint --json` (`violation_count=0`). | closed |
| T-12-05 | Tampering | `data/laws/countries/{by,cy,ge,ie,md,ua,ad}.json` & 12 untouched microstate JSONs | medium | mitigate | Lockstep 3-class `motorway.urban_limit == motorway.limit` alignment across `car`, `truck`, and `bus` on all 6 motorway territories (`BY 120/90/100`, `CY 100/80/100`, `GE 110/80/80`, `IE 120/90/100`, `MD 110/90/90`, `UA 130/90/90`), `ad.json` preserved at `40`, and zero diffs on the 12 untouched microstates (`ax,fo,gg,gi,im,je,li,mc,mt,sj,sm,va`) verified via `git diff a767c10..HEAD -- data/laws/countries/`, canonical JSON parity, and `tests/test_coach_speed_limits.py:72-96,496-532`. | closed |
| T-12-06 | Tampering | `render_osm_speed_drift_markdown()` (`src/ets2_realism/audit/osm_speeds.py`, `top_maxspeed_coach_by_highway`) | medium | mitigate | Neutralizes `\`, `` ` ``, `<`, `>`, `|`, `[`, `]`, and whitespace/newlines through `_sanitize_markdown_inline()` (`osm_speeds.py:114-128`) and shared helper `_format_overpass_highway_counts()` (`IN-01`, `osm_speeds.py:570-579,648-660`) enforcing `max_len=32` on highway keys and `max_len=40` on modal tag values while leaving empty-coach lines byte-identical. Verified by malicious-tag tests in `tests/test_audit_osm_speeds.py:1022-1197`. | closed |
| T-12-07 | Elevation of Privilege | `src/ets2_realism/audit/{models,overpass,osm_speeds}.py` AST DAG quarantine boundary | high | mitigate | Enforces dynamic AST DAG walls (`tests/test_cli_scaffold.py:695-765`, `test_phase5_ast_dag_isolation_walls`) forbidding `audit/` from importing `package`, `merge`, `publish`, `validate`, `cli`, or `openpyxl` and forbidding every subpackage outside `audit/` and `cli/` from importing `ets2_realism.audit`; zero writes to `data/laws/` exist in `audit/`. | closed |
| T-12-08 | Denial of Service | `fetch_overpass_speed_spot_checks()` & `fetch_taginfo_maxspeed_distributions()` (`src/ets2_realism/audit/overpass.py`) | medium | mitigate | Enforces `_ISO2_RE = ^[A-Z]{2}$` prior to Overpass QL construction, `MAX_OVERPASS_ISO2S = 10` fan-out cap, tags-only `out tags 500;`, HTTPS host allowlists (`OVERPASS_ALLOWED_HOSTS`, `TAGINFO_ALLOWED_HOSTS`), finite non-negative `sleep_seconds`, `rp in 1..100`, upfront empty/whitespace Taginfo key rejection (`WR-02`, `overpass.py:198-203`), and `redact_url_secrets()` on error strings (`overpass.py:29-58,82-120,175-203,265`). Verified by `tests/test_audit_osm_speeds.py:130-209,465-525,1365-1395`. | closed |
| T-12-09 | Tampering | `_extract_osm_country_speeds()` (`src/ets2_realism/audit/osm_speeds.py`) | low | mitigate | Tracks `(specificity, tag_rank)` priority tuples in `extracted_priority` (`osm_speeds.py:296-336`) so equal-specificity `maxspeed:coach` overrides earlier `maxspeed:bus` while `specificity=0` general rules still beat `specificity=1` filtered sub-rules, hardened with `WR-01` month-range seasonal conditional filtering (`osm_speeds.py:63-69`). Verified by `tests/test_audit_osm_speeds.py:850-1019,1296-1362`. | closed |
| T-12-10 | Repudiation | `data/laws/speed_audit_allowlist.json` (`statutory_rationale` across all 33 new `bus` entries) | high | mitigate | All 33 `bus` entries (`verified_date: 2026-12-13`) cite strictly primary EU/national statutes with zero `FORBIDDEN_LICENSE_TAINT_PATTERNS` markers; continuously enforced by `tests/test_license_taint_gate.py:264-292`, `tests/test_audit_osm_speeds.py:212-290,1200-1293`, `tests/test_coach_speed_limits.py:595-598`, and `ets2-realism audit taint --json` (`violation_count=0`). | closed |
| T-12-11 | Tampering | `data/laws/speed_audit_allowlist.json` schema integrity & `_ets2_realism_data` wheel inventory | medium | mitigate | Enforces strict frozen `SpeedAuditAllowlist` (`extra="forbid"`, duplicate key validator in `src/ets2_realism/audit/models.py:15-52`), UTF-8 no-BOM LF loader (`osm_speeds.py:139-145`), canonical sorted-key `serialize_registry_json_bytes()` parity (`tests/test_audit_osm_speeds.py:212-265`), and exact `240` bundled `_ets2_realism_data` wheel files (`tests/test_wheel_packaging.py:23,167-230`). | closed |
| T-12-12 | Tampering | Global 225-country Coach invariants, 55-country European statutory pins, ProMods parity & SII synthesis | medium | mitigate | Permanent Wave 0 offline regression suite (`tests/test_coach_speed_limits.py:168-598`) enforces 225-country invariants (`bus <= car`, `bus.urban_limit <= car.urban_limit`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75`, plus `WR-03` `0 == unlimited` sentinel guards and 9 negative mutation self-checks), exact 55 unique European Summer/Winter statutory pins, 6-country ProMods 3-class parity vs 13-microstate non-mutation, and 36-country `synthesize_speed_limits_sii()` -> `parse_speed_limits()` round-trip preserving `BG`/`RO`/`TR` `slow_road`/`uncommon` and all 24 rail blocks. | closed |
| T-12-13 | Information Disclosure | `render_*_description_txt()` (`package/metadata.py`), `_render_snapshot_diff_lines()` & `_render_initial_highlights()` (`publish/changelog.py`), `docs/USER_GUIDE.md`, `README.md` | medium | mitigate | Renders deterministic UTF-8 no-BOM LF clean-room Coach policy copy across Core, ProMods, and Combo `description.txt` (`metadata.py:29-40,141-307`), emits `_COACH_POLICY_DIFF_NOTE` strictly when `bus` speed limits change (`changelog.py:24-28,370-405`) plus aligned initial-release bullet (`IN-02`, `changelog.py:430-433`), and enforces `check_license_taint_bytes()`, `MAX_SCS_FILE_BYTES`, and regex rejection of volatile ISO dates/versions across `tests/test_package_icons_metadata.py:204-324`, `tests/test_publish_release.py:92-125,495-610`, and `tests/test_docs_sync.py:454-512`. | closed |
| T-12-14 | Tampering | `docs/USER_GUIDE.md` & `README.md` relative links, heading anchors, UTF-8/LF encoding, & hygiene | low | mitigate | Adds concise 5-row Coach policy section (`docs/USER_GUIDE.md:418-444`) linked from `README.md:27` (`docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy`), verified by `tests/test_docs_sync.py:202-287,454-512` (UTF-8 no-BOM LF, zero stale tokens, GFM `#anchor` + relative link resolution, standalone install ordering, `<= 15` table-row guard). | closed |
| T-12-15 | Elevation of Privilege | `src/ets2_realism/package/metadata.py` & `src/ets2_realism/publish/changelog.py` AST DAG import boundary | medium | mitigate | Zero imports from `ets2_realism.audit`, `ets2_realism.fetch`, `httpx`, or `openpyxl` in `metadata.py:1-15` and `changelog.py:1-20`; dynamically enforced by `tests/test_cli_scaffold.py:701-748` (`wall_specs["package"]`, `wall_specs["publish"]`, and universal `audit/` quarantine wall). | closed |
| T-12-16 | Repudiation | `data/laws/countries/{al,be,cz,dk,es,gr,lv,me,mk,nl,se,sk,xk}.json` (`bus` speed tables, `sources`, `statutory_notes`) | high | mitigate | Cites strictly primary HTTPS government/EU portals (`al.json` updated to `https://qbz.gov.al/`), clamps all remaining Vanilla `bus > car` inversions strictly inside `bus` with zero `car`/`truck` mutations (`validate_law_registry()` passed 225 countries; `tests/test_coach_speed_limits.py:168-598`), and passes `tests/test_license_taint_gate.py:264-292` and `ets2-realism audit taint --json` (`violation_count=0`). | closed |
| T-12-SC | Tampering | `pyproject.toml` / `uv.lock` PyPI package installs | high | mitigate | Zero PyPI packages installed, removed, or upgraded in Phase 12 (`git diff a767c10..HEAD --stat -- pyproject.toml uv.lock` empty; all verification executed offline via `uv run --offline`); existing locked dependencies continuously audited for zero copyleft licenses by `tests/test_cli_scaffold.py:487-536` (`test_zero_gpl_dependencies_in_lockfile_and_metadata`). | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above `block_on: medium` count toward `threats_open`*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| — | — | None (all 17 threats resolved via `mitigate` disposition with verified code/test controls). | — | — |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-19 | 17 | 17 | 0 | gsd-security-auditor (ASVS L2, `block_on: medium`) |

### Verification Evidence Summary
- **License-Taint Audit:** `uv run --offline ets2-realism audit taint --json` — **PASSED (`files_scanned=233, packages_scanned=0, snapshots_scanned=0, ok=true, violation_count=0`)**
- **Registry Contract Validation:** `uv run --offline ets2-realism registry validate` — **PASSED (`Registry validation passed (225 countries).`)**
- **25-Country Canonical JSON & Primary-Source Parity Check:** `git diff --name-only a767c10..HEAD -- data/laws/countries/` confirmed exact 25 modified European files (zero edits to 12 untouched ProMods microstates or `lt.json`), 25/25 byte-identical `serialize_registry_json_bytes()` round-trips, and 100% primary `https://` non-wiki `sources` (`ALL_25_CANONICAL_AND_PRIMARY_OK`)
- **Offline Security, Quarantine, Wheel & Contract Pytest Gate:**
  - `uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py tests/test_package_icons_metadata.py tests/test_docs_sync.py tests/test_registry_contracts.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods"` — **102 passed in 27.96s** (including AST DAG isolation walls, `240`-file wheel bundle inventory, `WR-01`..`WR-03` & `IN-01` hardening)
  - `cmd /c uv run --offline python -u -m pytest -q tests/test_publish_release.py -k "coach or initial_and_diff or max_limit" -m "not live_network and not local_ets2 and not local_promods"` — **3 passed, 13 deselected in 0.32s** (including `IN-02` initial-highlights & conditional Coach callout taint/boundary tests)
- **Supply Chain Immutability:** `git diff a767c10..HEAD --stat -- pyproject.toml uv.lock` — **empty**
- **Unregistered Threat Flags (SUMMARY.md):** none

---

## Sign-Off

- [x] All threats have a disposition (17 `mitigate`, 0 `accept`, 0 `transfer`)
- [x] Post-review security hardening verified (`WR-01`, `WR-02`, `WR-03`, `IN-01`, `IN-02` from `12-REVIEW-FIX.md`)
- [x] `threats_open: 0` confirmed (`17/17` closed at ASVS Level 2)
- [x] `status: secured` set in frontmatter

**Approval:** verified 2026-12-19
