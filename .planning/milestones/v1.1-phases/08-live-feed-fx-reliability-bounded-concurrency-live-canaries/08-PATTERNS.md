# Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries - Pattern Map

**Mapped:** 2026-12-02
**Phase Scope:** `FEED-01`, `FEED-02`, `FEED-03`, `FEED-04`, `FEED-05` (Locked decisions `D-01`..`D-10` in `08-CONTEXT.md`)
**Files analyzed:** 33 planned new/modified files (2 net-new test modules `tests/test_fetch_http.py` and `tests/test_live_canaries.py`, 3 data/config files `pyproject.toml`, `data/mappings/currencies.json`, `data/curated/tier3_fuel_baselines.json`, 15 modified source files, 11 modified test files, and read/optional verification of `state/prices.lock.json` — all 31 existing analog/target files verified git-tracked via `git ls-files`)
**Analogs found:** 33 / 33 (every target file has an exact or role-match git-tracked analog in the live v1.1 codebase)

---

## 1. Recommended Plan & Wave Structure (Zero File Conflicts)

Phase 8 decomposes into **6 focused plans across 5 execution waves** with **zero concurrent file edits** and **100% green `ruff check`, `ruff format --check`, `basedpyright`, and `pytest` after every single plan**:

```text
Pre-Plan Live Check (before Plan 08-04 execution):
  • Download & inspect one live copy of BFS DAM `su-d-05.02.91` `.xlsx`
    (sheet names, date row/column orientation, exact `Bleifrei 95`/`Bleifrei 98`/`Diesel` labels)
    so `08-04`'s `fetch_ch_bfs_lik()` parser and offline openpyxl unit fixture match live layout.

Wave 1 (Parallel Foundations — 100% disjoint source, data & test ownership):
├── Plan 08-01 (FEED-04 Part A — Transport Concurrency Primitives & FX Concurrency):
│     src/ets2_realism/fetch/http.py, src/ets2_realism/fetch/fx.py,
│     tests/test_fetch_http.py (NEW), tests/test_fetch_fx.py
└── Plan 08-02 (FEED-02 — Extended FX Sanity Envelopes & Dual-Regime excluded_providers):
      data/mappings/currencies.json,
      src/ets2_realism/normalize/{currencies,fx,__init__}.py,
      tests/{test_normalize_fx,test_global_registry_expansion}.py

Wave 2 (EU & Global Tier 1 PR #1 Fixes — depends on 08-01):
└── Plan 08-03 (FEED-01 EU & Global Tier 1 + D-07 Header/Timeout Tuning):
      src/ets2_realism/fetch/{ec_bulletin,national,global_tier1}.py,
      tests/{test_fetch_fuel,test_fetch_global_tier1,test_fetch_pipeline}.py

Wave 3 (Tier 2 Fixes, 5 Portal Retirements & Curated Tier 3 Refresh — depends on 08-01, 08-02, 08-03):
└── Plan 08-04 (FEED-01 Tier 2 + FEED-03 Retirements, RU Tier 3 Precedence & Lockstep):
      data/curated/tier3_fuel_baselines.json,
      src/ets2_realism/fetch/{tier2_portals,__init__,pipeline}.py,
      src/ets2_realism/normalize/lockfile.py,
      src/ets2_realism/publish/changelog.py,
      tests/{test_fetch_tier2_portals,test_normalize_fuel,test_global_registry_expansion,
             test_publish_release,test_fetch_pipeline}.py

Wave 4 (6-Stage Concurrent Pipeline & CLI --max-workers — depends on 08-04):
└── Plan 08-05 (FEED-04 Part B — 6-Stage fetch/pipeline.py & Bounded Two-Stage Concurrency):
      src/ets2_realism/fetch/pipeline.py, src/ets2_realism/cli.py,
      tests/test_fetch_pipeline.py

Wave 5 (Opt-In Live Canaries & Live ubuntu-latest Triage — depends on 08-05):
└── Plan 08-06 (FEED-05 Canaries + FEED-03 Live ubuntu-latest Triage for it_mimit/ar/br/jp):
      pyproject.toml, tests/test_cli_scaffold.py (minimal lockstep),
      tests/test_live_canaries.py (NEW),
      [conditional per live triage: src/ets2_realism/fetch/pipeline.py,
       data/curated/tier3_fuel_baselines.json, tests/test_fetch_pipeline.py]
```

### Shared-File Ownership & Dependency Matrix

| File Group | `08-01` | `08-02` | `08-03` | `08-04` | `08-05` | `08-06` | Why Disjoint & Green After Every Plan |
|---|---|---|---|---|---|---|---|
| `fetch/{http,fx}.py`, `tests/test_fetch_{http,fx}.py` | **Owner** | — | — | — | — | — | Establishes `_HostLimitedTransport`, per-request `timeout`, and FX concurrency constants first; `08-03`/`08-04`/`08-05` consume `timeout` and `DEFAULT_FETCH_MAX_WORKERS` without conflicts. |
| `data/mappings/currencies.json`, `normalize/{currencies,fx,__init__}.py`, `tests/test_normalize_fx.py` | — | **Owner** | — | — | — | — | 100% disjoint from `08-01`; `test_global_registry_expansion.py` is owned by `08-02` in Wave 1 and later by `08-04` in Wave 3 (never concurrently). |
| `fetch/{ec_bulletin,national,global_tier1}.py`, `tests/test_fetch_{fuel,global_tier1}.py` | — | — | **Owner** | — | — | — | Uses `fetch/http.py`'s new `timeout` override (`it_mimit` 45s, `ar_energia` 40s) and updates `tests/test_fetch_pipeline.py` mocks for `fuel_prices_eu` summary schema + `nl_cbs_80416ned` `$filter` URL in lockstep so pytest stays 100% green. |
| `fetch/{tier2_portals,__init__}.py`, `data/curated/tier3_fuel_baselines.json`, `normalize/lockfile.py`, `publish/changelog.py`, `tests/{test_fetch_tier2_portals,test_normalize_fuel,test_global_registry_expansion,test_publish_release}.py` | — | — | — | **Owner** | — | — | Atomically removes the 5 defunct Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) from `tier2_portals.py`, `fetch/__init__.py`, `lockfile.py`, `changelog.py`, `pipeline.py`, and all 5 test files simultaneously (zero transient `ImportError`!). Adds `RU` to `tier3_fuel_baselines.json` + updates `RU` precedence seam. |
| `fetch/pipeline.py` (6-stage refactor + concurrency), `cli.py`, `tests/test_fetch_pipeline.py` (concurrency/CLI tests) | — | — | *(mock update)* | *(Tier 2/RU seam)* | **Owner** | *(triage if demoted)* | Strictly serialized across Waves 2 -> 3 -> 4 -> 5; zero concurrent edits to `fetch/pipeline.py` or `tests/test_fetch_pipeline.py`. |
| `pyproject.toml`, `tests/test_cli_scaffold.py`, `tests/test_live_canaries.py` | — | — | — | — | — | **Owner** | Runs after `max_workers=8` exists in `run_price_fetch()` so the `< 90s` live dry-run canary and live `ubuntu-latest` triage run against the complete concurrent pipeline. |

> **Why `08-03` and `08-04` MUST NOT run concurrently in the same wave:**
> Both plans MUST update `tests/test_fetch_pipeline.py` to keep `pytest` green:
> 1. `08-03` switches `FUEL_PRICES_EU_URL` to `/live/api.php?action=summary` (changing mock response JSON in `tests/test_fetch_pipeline.py:244-253, 749-758, 805-814, 1279-1288`) and changes `nl_cbs_80416ned` from exact static URL match (`tests/test_fetch_pipeline.py:358`) to dynamic `$filter=Perioden%20ge%20...`.
> 2. `08-04` deletes the 5 retired Tier 2 URL constants imported at `tests/test_fetch_pipeline.py:50-59` and updates `RU` seed source at `tests/test_fetch_pipeline.py:429` plus Tier 2 pipeline tests at `1265-1525`.
> Serializing `08-03` (Wave 2) -> `08-04` (Wave 3) eliminates merge conflicts and guarantees every single plan passes full `pytest` cleanly.

> **Deferred Scope Boundaries (Do Not Pull Into Phase 8):**
> - Splitting `validate/workshop.py`, decomposing `merge/compose.py`, splitting `cli.py` into `cli/`, full `tests/test_cli_scaffold.py` modernization + `uv.lock` GPL-free gate, `tests/conftest.py` session fixtures, and `[tool.coverage.*]` `sysmon` config stay in **Phase 9 (`ARCH-01`..`ARCH-04`)**.
> - GitHub Actions 40-char SHA pinning, `publish`/`audit` workflow summary CLI subcommands, CI wheel-smoke / `--cov-fail-under=85` workflow wiring, and v1.1 docs/config sync stay in **Phase 10 (`CI-01`..`CI-04`)**.
> - Never weaken TLS `verify=True`, add non-public state root CAs, add paid proxies/headless browsers, or scrape non-open sites.

---

## 2. Live Codebase Audit Findings (Verified Against Disk)

### 2.1 Complete Audit of All References to the 5 Retired Tier 2 Portals (`FEED-03`, `D-05`)

Every reference to `ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef` (and uppercase URL/host constants) across `src/` and `tests/` (verified via `git grep`):

| # | File | Exact Line(s) | Current Content | Phase 8 Action (`08-04`) |
|---|---|---|---|---|
| 1 | `src/ets2_realism/fetch/tier2_portals.py` | `73-91, 97-101` | `RU_ROSSTAT_*`, `IL_MOE_*`, `AE_MOEI_*`, `ZA_DMRE_CEF_*`, `NG_NBS_*` URL & allowed-host constants | **Delete completely** |
| 2 | `src/ets2_realism/fetch/tier2_portals.py` | `103-116` | `TIER2_PORTAL_FEED_NAMES` (10 names) | Narrow to 5 active: `{"is_gasvaktin", "ch_bfs_lik", "md_anre", "mk_erc", "sa_aramco"}` |
| 3 | `src/ets2_realism/fetch/tier2_portals.py` | `284-333` | `_discover_xlsx_links`, `_NG_AGO_TOKEN_RE`, `_NG_PMS_TOKEN_RE`, `_NG_PCT_HEADER_RE`, `_iter_xlsx_rows` | **Delete `_NG_*` regexes**; keep `_discover_xlsx_links` / `_iter_xlsx_rows` ONLY if used by `ch_bfs_lik` BFS DAM `.xlsx` parser (otherwise delete dead helpers!) |
| 4 | `src/ets2_realism/fetch/tier2_portals.py` | `832-1219, 1300-1429` | `_match_ru_grade`, `_extract_ru_prices_from_rows`, `fetch_ru_rosstat`, `fetch_il_moe`, `fetch_ae_moei`, `_normalize_za_cents_to_zar`, `_extract_za_prices_from_matrix`, `fetch_za_dmre_cef`, `_parse_ng_nbs_national_average`, `fetch_ng_nbs` | **Delete completely** |
| 5 | `src/ets2_realism/fetch/tier2_portals.py` | `1431-1448` | `fetch_all_tier2_portals()` (10 collectors) | Narrow to 5 active collectors (`is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`) + `max_workers` + `timeout`/`max_retries` |
| 6 | `src/ets2_realism/fetch/__init__.py` | `113-137, 140-245` | Imports & `__all__` entries for 5 `*_URL` constants + 5 `fetch_*` functions | **Delete all 10 entries** (maintain strict `RUF022` ordering in `__all__`) |
| 7 | `src/ets2_realism/fetch/pipeline.py` | `78-83` | `_FEED_PRECEDENCE` entries for `ru_rosstat`, `il_moe`, `ae_moei`, `za_dmre_cef`, `ng_nbs` (`25`) | **Delete all 5 entries** from `_FEED_PRECEDENCE`; add `_RETIRED_TIER2_SOURCES` migration set for seamless lockfile transition |
| 8 | `src/ets2_realism/normalize/lockfile.py` | `55-68` | `MONTHLY_LIVE_SOURCES` contains `il_moe`, `ae_moei`, `za_dmre_cef`, `ng_nbs` | **Remove those 4 entries**; keep `{"no_ssb_09654", "co_sicom", "co_creg", "ch_bfs_lik", "mk_erc", "sa_aramco"}` |
| 9 | `src/ets2_realism/publish/changelog.py` | `51-64, 508-510` | `_TIER2_PORTAL_SOURCES` (lines `57-62`) + Attribution footer listing `"Russia Rosstat, Israel MoE, UAE MOEI, South Africa DMRE/CEF, ... Nigeria NBS"` | **Remove the 5 retired entries** from `_TIER2_PORTAL_SOURCES` and update attribution line `508-510` to the 5 active portals (`Iceland Gasvaktin MIT`, `Switzerland BFS OPEN-BY`, `Moldova ANRE`, `North Macedonia ERC`, `Saudi Aramco`) |
| 10 | `tests/test_fetch_tier2_portals.py` | `23-47, 165-205, 328-360, 448-621, 663-887` | Imports + unit tests for the 5 retired portals + circuit-breaker tests calling `fetch_ae_moei` + `test_fetch_all_tier2_portals_exact_10_feeds...` + HI-02/MD-03 tests calling `fetch_ng_nbs` | Delete defunct portal tests; retarget circuit-breaker tests (`157-205`) to active `fetch_sa_aramco`/`fetch_md_anre`, retarget HI-02 corrupt-deflate/UTF-16 XXE/empty-row-cap tests to `fetch_ch_bfs_lik` (which parses `.xlsx`!), update count assertion `10` -> `5` |
| 11 | `tests/test_fetch_pipeline.py` | `50-59, 1265-1525` | Imports + Tier 2 pipeline failure/live/bounds/WoW/`--no-tier2` tests referencing `AE_MOEI_URL`, `IL_MOE_URL`, `NG_NBS_URL`, `RU_ROSSTAT_URL`, `ZA_DMRE_CEF_URL` | Remove retired imports; retarget Tier 2 failure test to the 5 active portals (`tier2_feeds_failed == 5`); retarget live/bounds/WoW tests to active `is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`; add retired-portal migration test (`ru_rosstat`/`ae_moei` -> `tier3_curated_baseline` with zero `price_lockfile_retained`) |
| 12 | `tests/test_normalize_fuel.py` | `336-337, 341, 362` | Parametrized `MONTHLY_LIVE_SOURCES` staleness tests referencing `"ae_moei"` and `"za_dmre_cef"` | Retarget parametrized rows & line `362` to active monthly sources (`"ch_bfs_lik"`, `"sa_aramco"`, `"mk_erc"`) |
| 13 | `tests/test_publish_release.py` | `824, 927-932, 991` | Synthetic Tier 2 lock entry `"AE"/"ae_moei"`, attribution assertions for 5 retired portals, and MD-06 alert `scope="ae_moei"` | Retarget line `824` to `"SA"/"sa_aramco"`, line `991` to `scope="sa_aramco"`, and remove the 5 retired attribution assertions on lines `927-932` |

### 2.2 Live Data & Lockfile State (`currencies.json`, `tier3_fuel_baselines.json`, `prices.lock.json`)

Verified directly against disk:
- **`data/mappings/currencies.json`:** `151` currencies (`1` pinned `EUR`, `16` core, `134` extended), `225` `territory_currencies`, `verified_date: "2026-11-25"`.
  - Current entries needing Phase 8 updates:
    - `IRR`: `reference_rate_per_eur: 45500.0`, `sanity_min: 25000.0`, `sanity_max: 1200000.0` -> **`2140000.0`**, **`[400000.0, 6000000.0]`**
    - `VES`: `reference_rate_per_eur: 55.0`, `sanity_min: 20.0`, `sanity_max: 500.0` -> **`1012.0`**, **`[200.0, 5000.0]`**
    - `SYP`: `reference_rate_per_eur: 140.0`, `sanity_min: 80.0`, `sanity_max: 250.0` -> **`135.0`**, **`[70.0, 350.0]`**, `excluded_providers: ["fawazahmed0"]`, `regime_note: "..."`
    - `KPW`: `reference_rate_per_eur: 972.0`, `sanity_min: 500.0`, `sanity_max: 2500.0` -> **`985.0`**, **`[500.0, 2500.0]`**, `excluded_providers: ["frankfurter_v2"]`, `regime_note: "..."`
  - **CRITICAL Canonical JSON Contract (`tests/test_global_registry_expansion.py:118-121`):** `_assert_clean_room_canonical_json(DEFAULT_CURRENCIES_JSON_PATH, registry.model_dump(mode="json"))` asserts exact byte equality against `json.dumps(registry.model_dump(mode="json"), indent=2, sort_keys=True, ensure_ascii=False) + "\n"`. Therefore, adding `excluded_providers: list[str] = Field(default_factory=list)` and `regime_note: str | None = None` to `CurrencyMetadataEntry` means ALL 151 entries in `data/mappings/currencies.json` MUST be re-serialized via `registry.model_dump(mode="json")` (emitting `"excluded_providers": []` and `"regime_note": null` on the other 149 entries, just like `"fixed_peg_per_eur": null` is already emitted on every entry).
- **`data/curated/tier3_fuel_baselines.json`:** Currently `186` entries (`225 - 39` European territories), `verified_date: "2026-11-25"`.
  - **`RU` is currently ABSENT (`None`)**! Adding explicit curated `RU` raises the count to **`187`** (`(ALL_LOCKFILE_TERRITORY_ISO2S - EUROPEAN_TERRITORY_ISO2S) | {"RU"}`).
  - Existing `AE`, `IL`, `NG`, `ZA` (plus `AR`, `BR`, `JP`, `AU`) already exist in `tier3_fuel_baselines.json` with `verified_date: "2026-11-25"`; refresh `verified_date` and curated EUR/L prices for `RU`, `AE`, `IL`, `NG`, `ZA` (and any demoted triage countries in `08-06`), serialized canonically via `baselines_reg.model_dump(mode="json")` (zero taint markers — note `"IEA"`, `"GlobalPetrolPrices"`, `"MyLPG"`, `"OpenStreetMap"` are banned by `tests/test_global_registry_expansion.py:90-99` and `tests/test_license_taint_gate.py`!).
- **`state/prices.lock.json`:** Currently `updated_at: "2026-11-20T06:00:00Z"`, `151` FX rates, `225` countries, `0` alerts. `RU` currently has `source: "baseline_1.62_seeded"`, `data_date: "2026-11-20"`, `eur_per_liter: 0.851`.

### 2.3 Exact Code Seams Audit (`lockfile.py`, `pipeline.py`, `ec_bulletin.py`, `cli.py`, `test_cli_scaffold.py`)

1. **`_EU27_ISO2S` -> `EU27_ISO2S` (`src/ets2_realism/fetch/ec_bulletin.py:69-99`):**
   - Already defines all 27 EU member states (`AT..SK`, using `GR` not `EL`). Export public `EU27_ISO2S: Final[frozenset[str]]` (and keep `_EU27_ISO2S = EU27_ISO2S` alias for internal callers).
   - In `src/ets2_realism/fetch/pipeline.py:67-70, 528-530`: replace `_NON_EU_VANILLA_ISO2S` and `_NON_EU_PRIMARY_LIVE_ISO2S` with `iso2 not in EU27_ISO2S` (`D-03`), so `AU` and every future non-EU27 territory covered by `fuel_prices_eu` gets `fallback_used=False` and counts in `countries_updated`, while EU-27 fallback usage still gets `fallback_used=True`.
2. **`RU` Tier 3 Precedence & Retired Tier 2 Migration Seams (`D-06`):**
   - **`src/ets2_realism/normalize/lockfile.py:268-291` (`seed_initial_lockfile`):** Currently checks `if iso2 in baseline_eur_by_iso2:` BEFORE `elif iso2 in tier3_baselines:`. Invert branch order so **`if iso2 in tier3_baselines:` runs FIRST** (checking `PROMODS_EXTENDED_ISO2S` -> `PROMODS_CURATED_SEED_SOURCE`, else `TIER3_CURATED_BASELINE_SOURCE`), then `elif iso2 in baseline_eur_by_iso2:`, then `elif iso2 in EXTRA_EU_SEED_EUR_PRICES:`.
   - **`src/ets2_realism/fetch/pipeline.py:602-664` (Fallback/Retention Block):** Currently preserves `previous_entry.source` (`"baseline_1.62_seeded"`) when `previous_entry.source in SEEDED_LOCKFILE_SOURCES`, and retains any non-seeded `previous_entry` with a `price_lockfile_retained` warning. Must handle TWO clean migrations when `t3_entry is not None`:
     1. `previous_entry.source == BASELINE_SEEDED_SOURCE` -> upgrade to `TIER3_CURATED_BASELINE_SOURCE` / `TIER3_CURATED_BASELINE_LICENSE` / `data_date=t3_entry.verified_date` (upgrades `RU` from committed `state/prices.lock.json`!).
     2. `previous_entry.source in _RETIRED_TIER2_SOURCES` (`{"ru_rosstat", "ae_moei", "il_moe", "ng_nbs", "za_dmre_cef"}`, plus any demoted triage feed) -> migrate cleanly to `PROMODS_CURATED_SEED_SOURCE` (if `iso2 in PROMODS_EXTENDED_ISO2S`) else `TIER3_CURATED_BASELINE_SOURCE` with `data_date=t3_entry.verified_date` and **zero** `price_lockfile_retained` alert!
     3. **CRITICAL:** When `previous_entry.source in CURATED_TIER3_SOURCES` (already `tier3_curated_baseline` or `promods_curated_seed`), **keep `data_date=previous_entry.data_date`** so `tests/test_fetch_pipeline.py:785` (`assert entry.data_date == "2026-11-15"` on repriced ProMods entries) remains 100% green!
3. **`_FEED_PRECEDENCE` (`src/ets2_realism/fetch/pipeline.py:71-101`):**
   - `10`: `fuel_prices_eu` (retains supplemental grade merge into EC WOB/national/Tier 2 winners, e.g. `IT` `petrol_98`/`lpg`, `DK`/`GR`/`HR`/`SI`).
   - `20`: `fionnhughes_ec_wob`
   - `25`: 5 active Tier 2 portals (`is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`) — **remove** the 5 retired entries.
   - `30`: `ec_weekly_oil_bulletin`
   - `40`: 7 EU national + 9 Global Tier 1 (`uk_desnz`, `no_ssb_09654`, `fr_economie_ods`, `de_tankerkoenig`, `es_miteco`, `it_mimit`, `nl_cbs_80416ned`, `us_eia_v2`, `br_anp`, `ar_energia`, `co_sicom`, `co_creg`, `cl_cne`, `my_opendosm`, `jp_meti`, `kr_opinet`).
4. **`pyproject.toml` & `tests/test_cli_scaffold.py` Lockstep (`D-10`):**
   - `pyproject.toml:79-86`: currently `addopts = ["-ra", "--strict-markers"]` and 2 markers (`local_ets2`, `local_promods`).
   - `tests/test_cli_scaffold.py:154-156`: currently ONLY checks `pytest_cfg["testpaths"] == ["tests"]` and `pytest_cfg["pythonpath"] == ["src"]` (does NOT assert `addopts` or `markers` yet). In `08-06`, update `pyproject.toml` `addopts` to `["-ra", "--strict-markers", "-m", "not live_network"]`, register `"live_network: ..."`, and add a minimal lockstep assertion in `test_pyproject_metadata_and_quality_gates()` verifying `"not live_network"` is in `addopts` and `"live_network"` is registered in `markers`.
5. **`cli.py` (`_handle_fetch` lines `675-739`, `fetch_parser` lines `1591-1649`):**
   - Already imports `DEFAULT_TIMEOUT_SECONDS`, `HttpFetchError`, `redact_url_secrets`, `run_price_fetch` from `ets2_realism.fetch` (lines `35-40`).
   - Already validates `--timeout` returning exit code `1` with error on `sys.stderr` (lines `687-692`). Mirror that exact pattern for `--max-workers` (`default=DEFAULT_FETCH_MAX_WORKERS`, `1 <= max_workers <= MAX_FETCH_WORKERS`, exit code `1` on invalid values).

---

## 3. File Classification

All 31 existing files verified git-tracked via `git ls-files`.

| Plan | New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|---|
| `08-01` | `src/ets2_realism/fetch/http.py` | HTTP transport utility | sync streaming + retries | `src/ets2_realism/fetch/http.py` (self) | exact |
| `08-01` | `src/ets2_realism/fetch/fx.py` | FX collector service | request-response / batch | `src/ets2_realism/fetch/fx.py:277-406` | exact |
| `08-01` | `tests/test_fetch_http.py` **(NEW)** | transport unit test | MockTransport concurrency | `tests/test_fetch_fx.py:169-290,523-598,629-658` | role-match |
| `08-01` | `tests/test_fetch_fx.py` | FX collector unit test | MockTransport batch | `tests/test_fetch_fx.py:354-427` | exact |
| `08-02` | `data/mappings/currencies.json` | static JSON registry | read-only config | `data/mappings/currencies.json` (self) | exact |
| `08-02` | `src/ets2_realism/normalize/currencies.py` | Pydantic schema + loader | read-only JSON I/O | `src/ets2_realism/normalize/currencies.py:28-54,346-378` | exact |
| `08-02` | `src/ets2_realism/normalize/fx.py` | FX validation domain | pure transform | `src/ets2_realism/normalize/fx.py:114-145,242-413` | exact |
| `08-02` | `src/ets2_realism/normalize/__init__.py` | barrel facade | re-export | `src/ets2_realism/normalize/__init__.py` (self) | exact |
| `08-02` | `tests/test_normalize_fx.py` | FX validation test | pure unit assertions | `tests/test_normalize_fx.py:637-805` | exact |
| `08-02`/`08-04` | `tests/test_global_registry_expansion.py` | registry contract test | JSON hygiene + counts | `tests/test_global_registry_expansion.py:113-245` | exact |
| `08-03` | `src/ets2_realism/fetch/ec_bulletin.py` | EU fuel collector | request-response JSON/XLSX | `src/ets2_realism/fetch/ec_bulletin.py:66-99,474-568` | exact |
| `08-03` | `src/ets2_realism/fetch/national.py` | EU national collectors | request-response JSON/CSV | `src/ets2_realism/fetch/national.py:40-82,740-919` | exact |
| `08-03` | `src/ets2_realism/fetch/global_tier1.py` | Global Tier 1 collectors | request-response CKAN/CSV/XLSX | `src/ets2_realism/fetch/global_tier1.py:53-102,341-629,1301-1472` | exact |
| `08-03` | `tests/test_fetch_fuel.py` | EU collector tests | MockTransport | `tests/test_fetch_fuel.py:190-226,275-327,501-585` | exact |
| `08-03` | `tests/test_fetch_global_tier1.py` | Global Tier 1 tests | MockTransport | `tests/test_fetch_global_tier1.py:603-724,930-1043` | exact |
| `08-04` | `src/ets2_realism/fetch/tier2_portals.py` | Tier 2 guarded collectors | request-response HTML/XLSX/JSON | `src/ets2_realism/fetch/tier2_portals.py` (self) & `ec_bulletin.py:213-323` | exact |
| `08-04` | `src/ets2_realism/fetch/__init__.py` | barrel facade | re-export | `src/ets2_realism/fetch/__init__.py` (self) | exact |
| `08-04` | `data/curated/tier3_fuel_baselines.json` | curated Tier 3 registry | read-only JSON | `data/curated/tier3_fuel_baselines.json` (self) | exact |
| `08-04` | `src/ets2_realism/normalize/lockfile.py` | lockfile I/O & seeder | JSON I/O + staleness | `src/ets2_realism/normalize/lockfile.py:55-68,212-317` | exact |
| `08-04` | `src/ets2_realism/publish/changelog.py` | markdown renderer | pure transform | `src/ets2_realism/publish/changelog.py:51-64,495-516` | exact |
| `08-04` | `tests/test_fetch_tier2_portals.py` | Tier 2 unit tests | MockTransport + openpyxl | `tests/test_fetch_tier2_portals.py` (self) | exact |
| `08-04` | `tests/test_normalize_fuel.py` | lockfile/staleness tests | unit assertions | `tests/test_normalize_fuel.py:236-277,331-395` | exact |
| `08-04` | `tests/test_publish_release.py` | release/changelog tests | integration assertions | `tests/test_publish_release.py:810-1005` | exact |
| `08-04`/`08-05` | `src/ets2_realism/fetch/pipeline.py` | fetch orchestrator | 6-stage concurrent pipeline | `src/ets2_realism/fetch/pipeline.py` (self) | exact |
| `08-05` | `src/ets2_realism/cli.py` | CLI entrypoint | argparse -> handler | `src/ets2_realism/cli.py:675-739,1591-1649` | exact |
| `08-03`/`08-04`/`08-05` | `tests/test_fetch_pipeline.py` | pipeline integration tests | MockTransport + CLI | `tests/test_fetch_pipeline.py` (self) | exact |
| `08-06` | `pyproject.toml` | pytest marker config | config | `pyproject.toml:79-86` | exact |
| `08-06` | `tests/test_cli_scaffold.py` | scaffold contract test | TOML/AST checks | `tests/test_cli_scaffold.py:154-157` | exact |
| `08-06` | `tests/test_live_canaries.py` **(NEW)** | opt-in live canary suite | live HTTPS network | `tests/test_fetch_fx.py`, `tests/test_fetch_fuel.py`, `tests/test_audit_osm_speeds.py` | role-match |

---

## 4. Pattern Assignments (File-by-File)

### Plan `08-01`: Transport Concurrency Primitives, Per-Request Timeouts & FX Concurrency (`FEED-04` Part A)

#### `src/ets2_realism/fetch/http.py`
**Analog:** `src/ets2_realism/fetch/http.py:17-335` (self)

**Exact constants & helpers (`D-08`):**
```python
DEFAULT_TIMEOUT_SECONDS: Final[float] = 20.0
DEFAULT_MAX_RETRIES: Final[int] = 2
DEFAULT_MAX_RESPONSE_BYTES: Final[int] = 31_457_280  # 30 MiB
DEFAULT_MAX_XML_BYTES: Final[int] = 2_097_152  # 2 MiB
DEFAULT_FETCH_MAX_WORKERS: Final[int] = 8
MAX_FETCH_WORKERS: Final[int] = 16
DEFAULT_MAX_CONCURRENT_PER_HOST: Final[int] = 2
TIER2_DEFAULT_TIMEOUT_SECONDS: Final[float] = 10.0
TIER2_DEFAULT_MAX_RETRIES: Final[int] = 1
```
- **`validate_max_workers(max_workers: int) -> int`:**
  Reject `isinstance(max_workers, bool) or not (1 <= max_workers <= MAX_FETCH_WORKERS)` with `ValueError(f"max_workers must be between 1 and {MAX_FETCH_WORKERS}, got {max_workers!r}")`.
- **`_validate_request_timeout(timeout: float | httpx.Timeout | None) -> httpx.Timeout | None`:**
  - `None` -> `None`.
  - `isinstance(timeout, httpx.Timeout)`: check every non-`None` component in `(timeout.connect, timeout.read, timeout.write, timeout.pool)` is finite and `> 0.0` (raising `ValueError` otherwise), return `timeout`.
  - `isinstance(timeout, bool)`: raise `ValueError`.
  - `float`: check `math.isfinite(timeout) and timeout > 0.0`, return `httpx.Timeout(timeout)`.
- **`_SemaphoreReleasingStream(httpx.SyncByteStream)` & `_HostLimitedTransport(httpx.BaseTransport)`:**
  Copy the exact verified implementation from `.planning/research/v1.1-PACKAGING-CONCURRENCY.md:409-474`:
  - `from collections.abc import Callable, Iterator, Mapping, Sequence` + `import threading`.
  - `_SemaphoreReleasingStream` holds `threading.BoundedSemaphore` and releases **at most once** guarded by `threading.Lock` on either `__iter__` `BaseException` or `close()`.
  - `_HostLimitedTransport` maintains `dict[str, threading.BoundedSemaphore]` keyed by `request.url.host.lower()`. On `handle_request()`, acquires semaphore, calls `self._inner.handle_request(request)` (releasing immediately on `BaseException`), narrows `isinstance(response.stream, httpx.SyncByteStream)` (releasing + raising `TypeError` otherwise), wraps `response.stream = _SemaphoreReleasingStream(response.stream, sem)`, and forwards `close()` to `self._inner.close()`.
- **`create_http_client()` (lines `70-85`):**
  ```python
  def create_http_client(
      *,
      timeout: float = DEFAULT_TIMEOUT_SECONDS,
      transport: httpx.BaseTransport | None = None,
      max_connections: int | None = None,
      max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST,
  ) -> httpx.Client:
      if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0.0:
          raise ValueError(f"HTTP timeout must be finite and > 0.0, got {timeout!r}")
      if max_connections is not None and (isinstance(max_connections, bool) or max_connections < 1):
          raise ValueError(f"max_connections must be >= 1, got {max_connections!r}")
      if isinstance(max_per_host, bool) or max_per_host < 1:
          raise ValueError(f"max_per_host must be >= 1, got {max_per_host!r}")
      base_transport: httpx.BaseTransport = (
          transport
          if transport is not None
          else httpx.HTTPTransport(
              verify=True,
              limits=httpx.Limits(
                  max_connections=max(24, max_connections or 24),
                  max_keepalive_connections=16,
              ),
          )
      )
      wrapped_transport = _HostLimitedTransport(base_transport, max_per_host=max_per_host)
      return httpx.Client(
          verify=True,
          timeout=httpx.Timeout(timeout),
          headers={"User-Agent": DEFAULT_USER_AGENT},
          follow_redirects=False,
          transport=wrapped_transport,
      )
  ```
- **Per-request `timeout` on `fetch_bytes_with_retry()`, `_post_bytes_with_retry()`, `post_form_bytes_with_retry()`, `post_json_bytes_with_retry()`:**
  Add keyword-only `timeout: float | httpx.Timeout | None = None`. Validate via `resolved_timeout = _validate_request_timeout(timeout)` before the retry loop, and pass:
  ```python
  timeout=resolved_timeout if resolved_timeout is not None else httpx.USE_CLIENT_DEFAULT
  ```
  directly to `client.stream(...)` (avoids importing private `httpx._client.UseClientDefault`!).

#### `src/ets2_realism/fetch/fx.py`
**Analog:** `src/ets2_realism/fetch/fx.py:277-406` (self)

**Exact target pattern (`D-09`):**
- Add `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` to `fetch_all_fx_quotes()` (line `277`) and `run_fx_only_fetch()` (line `325`), validating via `validate_max_workers(max_workers)`.
- Extract single-provider wrapper `_fetch_single_fx_provider(provider_name, fn, client) -> tuple[str, RawFxProviderQuote | None, ProviderFetchStatus]`.
- When `max_workers == 1`: execute inline `[ _fetch_single_fx_provider(...) for ... in fetchers ]` (bypassing `ThreadPoolExecutor`).
- When `max_workers > 1`:
  ```python
  with ThreadPoolExecutor(max_workers=min(max_workers, len(fetchers))) as executor:
      futures = [
          executor.submit(_fetch_single_fx_provider, name, fn, client)
          for name, fn in fetchers
      ]
      results = [fut.result() for fut in futures]
  ```
- Reconstruct `quotes` and `statuses` in exact canonical `[frankfurter_v2, ecb_xml, fawazahmed0, cbr_xml]` submission order.
- **CRITICAL SEAM (`run_fx_only_fetch` line `343`):** KEEP `with create_http_client(timeout=timeout, transport=transport) as client:` with ONLY `timeout` and `transport` kwargs — do NOT pass `max_connections` or `max_per_host`, because `tests/test_fetch_fx.py:457-460, 485-498` and `tests/test_fetch_pipeline.py:1665-1668` monkeypatch `fx.create_http_client` with `(*, timeout=20.0, transport=None)`!

---

### Plan `08-02`: Extended FX Sanity Envelopes & Dual-Regime `excluded_providers` (`FEED-02`, `D-04`)

#### `src/ets2_realism/normalize/currencies.py` & `src/ets2_realism/normalize/__init__.py`
**Analog:** `src/ets2_realism/normalize/currencies.py:28-54,346-378`

**Exact target pattern:**
- Extend `CurrencyMetadataEntry` (lines `28-54`):
  ```python
  excluded_providers: list[str] = Field(default_factory=list)
  regime_note: str | None = None
  ```
  > **CRITICAL Pydantic `strict=True` Trap:** Use `list[str] = Field(default_factory=list)`, **NOT** `tuple[str, ...] = ()`! Empirically verified: under `ConfigDict(strict=True, frozen=True, extra="forbid")`, `tuple[str, ...]` rejects Python `list` inputs in `CurrencyMetadataEntry.model_validate({"excluded_providers": ["fawazahmed0"], ...})`, whereas `list[str]` works identically in both `model_validate_json()` and `model_validate()` (matching every other frozen model in `normalize/models.py` and `fetch/models.py`).
- Add field validation on `excluded_providers`: ensure every element is a non-empty stripped provider name (`min_length=1`, no whitespace/duplicates).
- Export immutable lookup map in `normalize/currencies.py` (and re-export in `normalize/__init__.py` in strict `RUF022` order):
  ```python
  CURRENCY_EXCLUDED_PROVIDERS: Final[dict[str, frozenset[str]]] = {
      code: frozenset(meta.excluded_providers)
      for code, meta in sorted(_DEFAULT_CURRENCY_REG.currencies.items())
      if meta.excluded_providers
  }
  ```

#### `data/mappings/currencies.json`
**Analog:** `data/mappings/currencies.json` (self)

**Exact target updates (`D-04`):**
- Update `verified_date` to `"2026-12-02"` (or current verification date).
- Update 4 currency entries:
  - `IRR`: `reference_rate_per_eur: 2140000.0`, `sanity_min: 400000.0`, `sanity_max: 6000000.0`, `excluded_providers: []`, `regime_note: "Commercial/market IRR/EUR band updated for 2026 market rate (~2.14M IRR/EUR)."`
  - `VES`: `reference_rate_per_eur: 1012.0`, `sanity_min: 200.0`, `sanity_max: 5000.0`, `excluded_providers: []`, `regime_note: "Post-2025/2026 VES devaluation band (~1,012 VES/EUR)."`
  - `SYP`: `reference_rate_per_eur: 135.0`, `sanity_min: 70.0`, `sanity_max: 350.0`, `excluded_providers: ["fawazahmed0"]`, `regime_note: "Post-2026-01-01 100:1 SYP redenomination (Decree 293); fawazahmed0 excluded while lagging on legacy 100x scale."`
  - `KPW`: `reference_rate_per_eur: 985.0`, `sanity_min: 500.0`, `sanity_max: 2500.0`, `excluded_providers: ["frankfurter_v2"]`, `regime_note: "Permanent dual-regime split vs DPRK official state peg (~142); frankfurter_v2 excluded in favor of international cross rate."`
- Re-serialize **the entire file** via `json.dumps(registry.model_dump(mode="json"), indent=2, sort_keys=True, ensure_ascii=False) + "\n"` (UTF-8 no-BOM LF) so all 151 entries include canonical `"excluded_providers"` and `"regime_note"` keys and pass `_assert_clean_room_canonical_json()`.

#### `src/ets2_realism/normalize/fx.py`
**Analog:** `src/ets2_realism/normalize/fx.py:242-328,389-413`

**Exact target pattern (`D-04`):**
- Import `CURRENCY_EXCLUDED_PROVIDERS` from `ets2_realism.normalize.currencies`.
- Inside `_validate_single_currency()` (lines `254-328`):
  ```python
  excluded = CURRENCY_EXCLUDED_PROVIDERS.get(currency, frozenset())
  primary_excluded = PRIMARY_FX_PROVIDER in excluded

  if primary_excluded:
      primary_data, primary_err = None, None
  else:
      primary_data, primary_err = _extract_provider_rate(
          provider_quotes, PRIMARY_FX_PROVIDER, currency
      )
      if primary_err is not None:
          ...

  validator_candidates: list[tuple[str, float, str]] = []
  for candidate_provider in _validator_chain_for(currency):
      if candidate_provider in excluded:
          continue
      ...
  ```
- At lines `284-298`:
  ```python
  is_single_source_extended = is_extended and (
      currency not in _ALL_ECB_COVERED or bool(excluded)
  )
  ...
  elif validator_candidates:
      active_provider, active_rate, active_date = validator_candidates[0]
      remaining_validators = validator_candidates[1:]
      if (is_single_source_extended or primary_excluded) and primary_err is None:
          fallback_used = False
      else:
          ...  # existing fx_primary_fallback warning unchanged
  ```
- Verify all 3 invariants:
  1. `SYP` (`frankfurter_v2=133.68`, `fawazahmed0=14255.49`): `fawazahmed0` skipped BEFORE sanity check -> zero `fx_sanity_rejected`, zero `fx_divergence_rejected`, zero `fx_validator_unavailable`, `provider="frankfurter_v2"`, `fallback_used=False`.
  2. `KPW` (`frankfurter_v2=142.49`, `fawazahmed0=986.77`): `frankfurter_v2` skipped BEFORE sanity check -> `fawazahmed0` promoted cleanly with `fallback_used=False`, zero `fx_sanity_rejected`, zero `fx_primary_fallback`, zero `fx_validator_unavailable`.
  3. Convertible currencies (`excluded == frozenset()`): strict 10% (`DIVERGENCE_REJECT_PCT`) cross-validation gate and core `fx_primary_fallback` alerts are 100% unchanged!

#### `tests/test_normalize_fx.py` & `tests/test_global_registry_expansion.py`
- **`tests/test_normalize_fx.py`:**
  - Line `706`: update `pytest.approx(140.0)` -> `pytest.approx(135.0)` (or `pytest.approx(ALL_REFERENCE_FX_RATES["SYP"])`).
  - Lines `755-787` (`test_healthy_global_fx_run_emits_zero_spurious_non_ecb_extended_alerts_hi03`): **CRITICAL FIX!** Because `SYP` now excludes `fawazahmed0`, include `"SYP"` in `ff_rates` (matching live `frankfurter_v2`, which covers `SYP`) AND assert `res.rates["SYP"].provider == "frankfurter_v2"` while all other non-ECB extended currencies (including `KPW`) use `provider == "fawazahmed0"` with `res.alerts == []`!
  - Add dedicated test `test_dual_regime_excluded_providers_syp_kpw_and_updated_irr_ves_bands()` verifying live PR #1 quotes (`IRR=2139931/2140579.63`, `VES=1012.45/1012.09`, `SYP=133.68/14255.49`, `KPW=142.49/986.77`) produce zero alerts, `fallback_used=False`, and convertible currency >10% divergence still rejects hard!
- **`tests/test_global_registry_expansion.py`:**
  - Lines `143-144`: update `SYP` `sanity_min == pytest.approx(70.0)`, `sanity_max == pytest.approx(350.0)`, plus assert `excluded_providers` on `SYP` (`["fawazahmed0"]`) and `KPW` (`["frankfurter_v2"]`), and updated `IRR`/`VES` bands.

---

### Plan `08-03`: EU & Global Tier 1 PR `#1` Feed Fixes & Header/Timeout Tuning (`FEED-01`, `D-01`, `D-02`, `D-07`)

#### `src/ets2_realism/fetch/ec_bulletin.py`
**Analog:** `src/ets2_realism/fetch/ec_bulletin.py:66-99,474-568`

**Exact target changes (`D-02`, `D-03`):**
- Line `66`:
  ```python
  FUEL_PRICES_EU_URL: Final[str] = "https://www.fuel-prices.eu/live/api.php?action=summary"
  FUEL_PRICES_EU_LICENSE: Final[str] = "Data: fuel-prices.eu, CC BY 4.0"
  ```
- Line `69`: rename `_EU27_ISO2S` -> public `EU27_ISO2S: Final[frozenset[str]]` (keeping `_EU27_ISO2S = EU27_ISO2S` alias if convenient).
- `fetch_fuel_prices_eu()` (lines `474-568`):
  - Map all 5 multi-grade fields from `fuels.{diesel, sp95, sp98, gpl, e85}.avg`:
    ```python
    _FUEL_PRICES_EU_GRADE_MAP: Final[tuple[tuple[str, FuelGrade], ...]] = (
        ("diesel", "diesel"),
        ("sp95", "petrol_95"),
        ("sp98", "petrol_98"),
        ("gpl", "lpg"),
        ("e85", "e85"),
    )
    ```
  - Validate `obj.get("ok") is True`, read `data = obj.get("data")` (`dict`), extract `countries = data.get("countries")` (`list[dict]` or `dict[str, dict]`).
  - For each country entry: read ISO-2 code (`entry.get("code") or entry.get("country_code") or entry.get("iso2") or entry.get("iso")`), normalize via `normalize_iso2_alias()`, skip if not in `ALL_LOCKFILE_TERRITORY_ISO2S`; extract `fuels` dict and read `fuel_obj.get("avg")` via `parse_positive_float()`; extract per-country `data_date` via `extract_iso_date(entry.get("last_fetched_iso"))` (falling back to top-level date/timestamp or UTC today).
  - Emit `RawCountryFuelQuote(..., currency="EUR", unit_basis="eur_per_liter", source="fuel_prices_eu", license=FUEL_PRICES_EU_LICENSE, data_date=country_date)`.
  - Overall `RawFuelFeedResult(..., data_date=max(q.data_date for q in quotes))`.

#### `src/ets2_realism/fetch/national.py`
**Analog:** `src/ets2_realism/fetch/national.py:40-82,740-919`

**Exact target changes (`D-01`, `D-07`, `D-09`):**
- **`NO_SSB_09654_URL` (lines `40-42`):**
  ```python
  NO_SSB_09654_URL: Final[str] = (
      "https://data.ssb.no/api/pxwebapi/v2/tables/09654/data"
      "?lang=en&valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser&valueCodes[Tid]=top(3)"
  )
  ```
  Existing JSON-stat2 parser (`fetch_no_ssb_09654`, lines `268-459`) needs zero logic changes!
- **`NL_CBS_80416NED_URL` & `fetch_nl_cbs_80416ned()` (lines `76-78, 817-901`):**
  ```python
  NL_CBS_80416NED_URL: Final[str] = "https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet"
  _NL_CBS_LOOKBACK_WINDOWS_DAYS: Final[tuple[int, ...]] = (30, 90)
  ```
  - Add `now_date: date | None = None` parameter to `fetch_nl_cbs_80416ned(client, *, now_date: date | None = None, sleep_fn: Callable[[float], None] | None = None)`.
  - Compute `anchor = now_date if now_date is not None else datetime.now(UTC).date()`.
  - **CRITICAL URL ENCODING TRAP:** Do NOT pass `$filter` via `params=` (empirically verified: `httpx.URL` encodes `$` as `%24` and spaces as `+`). Build the URL string directly:
    ```python
    cutoff = (anchor - timedelta(days=lookback_days)).strftime("%Y%m%d")
    query_url = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'{cutoff}'&$top=100"
    ```
  - Loop over `_NL_CBS_LOOKBACK_WINDOWS_DAYS` (`30`, then single `90`-day fallback ONLY if `value` is an empty list `[]` or yields no daily `YYYYMMDD` rows).
- **`fetch_it_mimit()` (lines `740-814`, `D-07`):**
  - Add per-request timeout & browser-like Accept headers:
    ```python
    IT_MIMIT_TIMEOUT: Final[httpx.Timeout] = httpx.Timeout(
        connect=10.0, read=45.0, write=10.0, pool=10.0
    )
    _IT_MIMIT_HEADERS: Final[dict[str, str]] = {
        "Accept": "text/csv,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9",
    }
    ```
  - Pass `headers=_IT_MIMIT_HEADERS, timeout=IT_MIMIT_TIMEOUT` to `fetch_bytes_with_retry()`.
- **`fetch_all_national_feeds()` (lines `904-919`, `D-09`):**
  - Add `now_date: date | None = None` and `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` (validated via `validate_max_workers()`).
  - Execute inline when `max_workers == 1`, or via `ThreadPoolExecutor(max_workers=min(max_workers, len(tasks)))` gathering `[fut.result() for fut in futures]` in fixed canonical order `[uk, no, fr, de, es, it, nl]`.
  - **Keep `de_tankerkoenig`'s internal 5-city loop strictly sequential** inside its single worker thread!

#### `src/ets2_realism/fetch/global_tier1.py`
**Analog:** `src/ets2_realism/fetch/global_tier1.py:53-102,341-629,1301-1472`

**Exact target changes (`D-01`, `D-07`, `D-09`):**
- **`AR_ENERGIA_*` (lines `64-73, 461-540`):**
  ```python
  AR_ENERGIA_CKAN_PRIMARY_URL: Final[str] = (
      "https://datos.gob.ar/api/3/action/package_show?id=precios-en-surtidor"
  )
  AR_ENERGIA_CKAN_FALLBACK_URL: Final[str] = (
      "https://datos.energia.gob.ar/api/3/action/package_show?id=precios-en-surtidor"
  )
  AR_ENERGIA_TIMEOUT_SECONDS: Final[float] = 40.0
  ```
  - In `_discover_ar_energia_csv_url()` (line `488`), **only** upgrade `http://` -> `https://` when hostname is in `AR_ENERGIA_ALLOWED_HOSTS` BEFORE calling `validate_https_url()`:
    ```python
    parsed = urlsplit(url)
    if (
        parsed.scheme.lower() == "http"
        and parsed.hostname
        and parsed.hostname.lower() in AR_ENERGIA_ALLOWED_HOSTS
    ):
        url = urlunsplit(parsed._replace(scheme="https"))
    return validate_https_url(url, AR_ENERGIA_ALLOWED_HOSTS)
    ```
  - Pass `timeout=AR_ENERGIA_TIMEOUT_SECONDS` to both CKAN and CSV `fetch_bytes_with_retry()` calls in `fetch_ar_energia()`.
- **`fetch_br_anp()` (lines `350-356`, `D-07`):**
  Pass `headers={"Accept": "text/csv,*/*;q=0.8", "Accept-Language": "pt-BR,pt;q=0.9"}` to `fetch_bytes_with_retry()`.
- **`fetch_jp_meti()` (lines `1308-1322`, `D-07`):**
  Pass `headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "ja,en;q=0.8"}` on the landing HTML fetch (and `Accept-Language` on `.xlsx`).
- **`fetch_all_global_tier1_feeds()` (lines `1454-1472`, `D-09`):**
  Add `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` (validated via `validate_max_workers()`), inline bypass at `1`, fixed canonical order `[us, br, ar, co, cl, my, jp, kr]`.

#### Lockstep Test Updates in `08-03`
- **`tests/test_fetch_fuel.py`:** Update `test_fetch_fuel_prices_eu_*` (lines `190-225, 688-720`) for `/live/api.php?action=summary` (including `AU` + 4-grade `IT` + `"Data: fuel-prices.eu, CC BY 4.0"`), update `test_fetch_nl_cbs_80416ned_*` (lines `537-585`) to assert dynamic `$filter=Perioden%20ge%20'YYYYMMDD'&$top=100` with injectable `now_date` + 90-day empty-value fallback retry, verify `NO_SSB_09654_URL` contains `valueCodes[PetroleumProd]=*` and `valueCodes[ContentsCode]=Priser`, and assert `it_mimit` sends `Accept`/`Accept-Language` headers and `45s` read timeout.
- **`tests/test_fetch_global_tier1.py`:** Assert `AR_ENERGIA_CKAN_*` uses `precios-en-surtidor`, add test for allowlisted `http://datos.energia.gob.ar/...` -> `https://` upgrade AND rejection of non-allowlisted `http://evil.example/...`, assert `40.0s` timeout passed, and assert `br_anp`/`jp_meti` headers + `fetch_all_global_tier1_feeds(..., max_workers=4)` canonical ordering.
- **`tests/test_fetch_pipeline.py` (minimal mock updates only):** Update `FUEL_PRICES_EU_URL` mock JSON at lines `244-253, 749-758, 805-814, 1279-1288` to `/live/api.php?action=summary` shape, and change line `358` `if url == NL_CBS_80416NED_URL:` -> `if url.startswith(NL_CBS_80416NED_URL):`!

---

### Plan `08-04`: Tier 2 Fixes (`ch_bfs_lik`, `sa_aramco`), 5 Portal Retirements & Curated Tier 3 Refresh (`FEED-01` Tier 2 + `FEED-03`)

#### `src/ets2_realism/fetch/tier2_portals.py`
**Analog:** `src/ets2_realism/fetch/tier2_portals.py` (self) & `src/ets2_realism/fetch/ec_bulletin.py:213-323` (OOXML `.xlsx` parsing)

**Exact target changes (`D-01`, `D-05`, `D-08`, `D-09`):**
1. **Delete all 5 defunct portals completely (`D-05`):** remove `RU_ROSSTAT_*`, `IL_MOE_*`, `AE_MOEI_*`, `ZA_DMRE_CEF_*`, `NG_NBS_*`, their helpers (`_match_ru_grade`, `_extract_ru_prices_from_rows`, `_normalize_za_cents_to_zar`, `_extract_za_prices_from_matrix`, `_NG_*_RE`, `_parse_ng_nbs_national_average`), and all 5 `fetch_*` functions.
2. **Narrow `TIER2_PORTAL_FEED_NAMES`:**
   ```python
   TIER2_PORTAL_FEED_NAMES: Final[frozenset[str]] = frozenset(
       {
           "is_gasvaktin",
           "ch_bfs_lik",
           "md_anre",
           "mk_erc",
           "sa_aramco",
       }
   )
   ```
3. **Rewrite `ch_bfs_lik` for BFS DAM `su-d-05.02.91` `.xlsx` (`D-01` — verify exact sheet/column layout during pre-plan check!):**
   - Replace retired PxWeb URL (`px-x-0501000000_105.px`) and delete `CH_BFS_PXWEB_QUERY` and dead `post_json_bytes_with_retry` import (if unused).
   - Set:
     ```python
     CH_BFS_LIK_URL: Final[str] = (
         "https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master"
     )
     CH_BFS_LIK_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset(
         {"dam-api.bfs.admin.ch", "www.bfs.admin.ch"}
     )
     ```
   - Parse the downloaded `.xlsx` via `validate_ooxml_zip_safety(raw)` + `openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)` (enforcing `TIER2_MAX_XLSX_BYTES` and `TIER2_MAX_XLSX_ROWS`), extracting latest monthly `Bleifrei 95` -> `petrol_95`, `Bleifrei 98` -> `petrol_98`, and `Diesel` -> `diesel` (CHF/L) with license `"BFS/LIK (OPEN-BY)"` (retaining BFS `OPEN-BY` attribution per `FEED-01`).
   - Raise `Tier2SelectorDriftError` when expected fuel rows/columns or dated values are missing.
4. **Upgrade `sa_aramco` parser (`D-01`):**
   - Retain existing `extract_html_tables(html)` loop as primary check.
   - If `"diesel" not in prices or "petrol_95" not in prices`, run block-sequence scanning over `blocks = extract_html_text(html)`:
     - Match label blocks (`Gasoline 91` -> `petrol_92`, `Gasoline 95` -> `petrol_95`, `Gasoline 98` -> `petrol_98`, `Diesel` -> `diesel`; explicitly ignore `Kerosene`).
     - Pair each label block with an adjacent numeric price token (`blocks[i - 1]` or `blocks[i + 1]`, or inline price in `blocks[i]` after the grade token — taking care NOT to capture the octane numbers `91`/`95`/`98` as the price!).
     - Example live pattern from `v1.1-LIVE-FEEDS.md:144-149`: `blocks = ["Prices for the month of November 2026 (﷼ /liter)", "2.18", "Gasoline 91", "2.33", "Gasoline 95", "5.09", "Gasoline 98", "1.79", "Diesel", "1.75", "Kerosene"]` -> `blocks[i - 1]` parses cleanly to `2.18`, `2.33`, `5.09`, `1.79` while skipping `Kerosene`!
5. **Tighter Tier 2 budget (`D-08`) & `max_workers` (`D-09`):**
   - Add `timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS` (`10.0`) and `max_retries: int = TIER2_DEFAULT_MAX_RETRIES` (`1`) to every active Tier 2 collector (`fetch_is_gasvaktin`, `fetch_ch_bfs_lik`, `fetch_md_anre`, `fetch_mk_erc`, `fetch_sa_aramco`) and `fetch_all_tier2_portals()`, forwarding `timeout=timeout, max_retries=max_retries` into `fetch_bytes_with_retry()`.
   - Add `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` to `fetch_all_tier2_portals()` (inline bypass at `1`, fixed canonical order `[is_gasvaktin, ch_bfs_lik, md_anre, mk_erc, sa_aramco]`).

#### `src/ets2_realism/fetch/__init__.py`
- Remove the 5 retired `*_URL` and 5 retired `fetch_*` imports & `__all__` entries.
- Add exports for new public constants/helpers in strict **`RUF022`** order (UPPER_CASE constants first alphabetically, then classes alphabetically, then functions alphabetically):
  - `DEFAULT_FETCH_MAX_WORKERS`, `DEFAULT_MAX_CONCURRENT_PER_HOST`, `EU27_ISO2S`, `MAX_FETCH_WORKERS`, `TIER2_DEFAULT_MAX_RETRIES`, `TIER2_DEFAULT_TIMEOUT_SECONDS`, `validate_max_workers`.

#### `data/curated/tier3_fuel_baselines.json`, `src/ets2_realism/normalize/lockfile.py`, `src/ets2_realism/publish/changelog.py`, & `src/ets2_realism/fetch/pipeline.py` (Tier 2/RU/`fuel_prices_eu` Seams)
- **`data/curated/tier3_fuel_baselines.json`:** Add explicit `CC BY 4.0` curated `"RU"` entry + refresh `verified_date` & curated EUR/L prices for `RU`, `AE`, `IL`, `NG`, `ZA` (zero forbidden taint strings; canonically serialized via `Tier3FuelBaselineRegistry.model_dump(mode="json")`).
- **`src/ets2_realism/normalize/lockfile.py`:**
  - Lines `55-68`: remove `"il_moe"`, `"ae_moei"`, `"za_dmre_cef"`, `"ng_nbs"` from `MONTHLY_LIVE_SOURCES`.
  - Lines `268-291` (`seed_initial_lockfile`): check `if iso2 in tier3_baselines:` BEFORE `elif iso2 in baseline_eur_by_iso2:` so curated `RU` resolves to `TIER3_CURATED_BASELINE_SOURCE` (`"tier3_curated_baseline"`, `"CC BY 4.0"`, 180-day staleness window).
- **`src/ets2_realism/publish/changelog.py`:**
  - Lines `51-64`: narrow `_TIER2_PORTAL_SOURCES` to the 5 active portals.
  - Lines `508-510`: update attribution line to the 5 active Tier 2 portals (`Iceland Gasvaktin MIT`, `Switzerland BFS OPEN-BY`, `Moldova ANRE`, `North Macedonia ERC`, `Saudi Aramco`).
- **`src/ets2_realism/fetch/pipeline.py` (minimal seam updates in `08-04`, refactored into 6 stages in `08-05`):**
  - Remove the 5 retired portal keys from `_FEED_PRECEDENCE` (lines `78-83`).
  - Import `EU27_ISO2S` from `ets2_realism.fetch.ec_bulletin`; replace `_NON_EU_VANILLA_ISO2S`/`_NON_EU_PRIMARY_LIVE_ISO2S` with `iso2 not in EU27_ISO2S` (`D-03`).
  - Add `_RETIRED_TIER2_SOURCES: Final[frozenset[str]] = frozenset({"ru_rosstat", "ae_moei", "il_moe", "ng_nbs", "za_dmre_cef"})` and update lines `604-639` so `BASELINE_SEEDED_SOURCE` (when `t3_entry is not None`) and `_RETIRED_TIER2_SOURCES` migrate cleanly to curated Tier 3 (`TIER3_CURATED_BASELINE_SOURCE` / `PROMODS_CURATED_SEED_SOURCE`, `t3_entry.verified_date`) with **zero** `price_lockfile_retained` alerts while preserving existing `CURATED_TIER3_SOURCES` `data_date` on repricing!

---

### Plan `08-05`: 6-Stage `fetch/pipeline.py`, Bounded Two-Stage Concurrency & `--max-workers` CLI (`FEED-04` Part B)

#### `src/ets2_realism/fetch/pipeline.py`
**Analog:** `src/ets2_realism/fetch/pipeline.py` (self) & `.planning/research/v1.1-PACKAGING-CONCURRENCY.md:493-528`

**Exact 6-stage decomposition (`D-09`, `~75`-LOC `run_price_fetch()` orchestrator):**
1. **Typed internal stage DTOs (`@dataclass(frozen=True)`):**
   - `_PipelineContext`: `now_dt`, `now_iso`, `now_date_str`, `existing_lock`, `baseline_seed`, `tier3_baselines`, `tier2_timeout` (`min(timeout, TIER2_DEFAULT_TIMEOUT_SECONDS)`).
   - `_FxStageOutcome`: `validation: FxValidationResult`, `provider_statuses: list[ProviderFetchStatus]`, `alerts: list[LockAlert]`.
   - `_FuelStageOutcome`: `all_fuel_results: list[RawFuelFeedResult]`.
   - `_ProviderTally`: `provider_statuses`, `alerts`, `eu_ok`, `eu_fail`, `global_ok`, `global_fail`, `tier2_ok`, `tier2_fail`.
   - `_TerritoryMergeOutcome`: `countries: dict[str, CountryFuelLockEntry]`, `countries_updated: int`, `countries_fallback: int`, `alerts: list[LockAlert]`.
2. **6 internal stage helpers:**
   - **Stage 1 — `_handle_seed_or_fx_only()` & `_load_pipeline_context()`:** Validates `max_workers` (`validate_max_workers(max_workers)`), handles `seed_offline=True` (resolving bundled baseline, writing CWD lockfile if `write_lock`) and `fx_only=True` (delegating to `run_fx_only_fetch(..., max_workers=max_workers)`), or loads existing lockfile, baseline seed, and Tier 3 baselines.
   - **Stage 2 — `_run_fx_stage(client, ctx, *, max_workers, sleep_fn) -> _FxStageOutcome`:** Calls module-level `fetch_all_fx_quotes(client, sleep_fn=sleep_fn, max_workers=max_workers)` and `cross_validate_fx_rates(..., include_extended=True)`. Returns early-abort signal if `not fx_validation.ok`.
   - **Stage 3 — `_run_fuel_feeds_stage(client, ctx, *, include_global, include_tier2, tankerkoenig_api_key, eia_api_key, opinet_api_key, cne_api_token, max_workers, sleep_fn) -> _FuelStageOutcome`:**
     - Builds fixed canonical task list resolved **at call time** (preserving monkeypatch seams!):
       - Slot `0`: `lambda: fetch_ec_weekly_oil_bulletin(client, sleep_fn=sleep_fn)`
       - Slots `1..7`: 7 EU national feeds (`fetch_uk_desnz`, `fetch_no_ssb_09654`, `fetch_fr_economie`, `fetch_de_tankerkoenig(..., api_key=tankerkoenig_api_key)`, `fetch_es_miteco`, `fetch_it_mimit`, `fetch_nl_cbs_80416ned(..., now_date=ctx.now_dt.date())`)
       - Slot `8`: `lambda: fetch_fuel_prices_eu(client, sleep_fn=sleep_fn)` *(resolved via module global for monkeypatch test at `test_fetch_pipeline.py:699`!)*
       - Slots `9..16` (if `include_global`): 8 Global Tier 1 feeds (`us_eia_v2`, `br_anp`, `ar_energia`, `co_sicom`, `cl_cne`, `my_opendosm`, `jp_meti`, `kr_opinet`)
       - Slots `17..21` (if `include_tier2`): 5 active Tier 2 portals with `timeout=ctx.tier2_timeout, max_retries=TIER2_DEFAULT_MAX_RETRIES`
     - If `max_workers == 1`: execute `[task() for task in tasks]` inline (zero thread pool overhead).
     - Else: `with ThreadPoolExecutor(max_workers=max_workers) as pool: futures = [pool.submit(task) for task in tasks]; results = [fut.result() for fut in futures]` (**NEVER `as_completed()`**!).
     - **Stage 2b (conditional sequential fallback):** If `not ec_wob.ok or len(ec_wob.quotes) < 27`, call `fetch_fionnhughes_fallback(client, sleep_fn=sleep_fn)` and insert it right after the national results slot (preserving exact canonical `provider_statuses` ordering!).
   - **Stage 4 — `_compile_provider_statuses_and_tallies(all_fuel_results) -> _ProviderTally`:** Builds `ProviderFetchStatus` entries, outage alerts (`feed_outage` / `global_tier1_outage` / `tier2_portal_outage` or `feed_res.error_code`), and counts EU/Global/Tier 2 succeeded & failed feeds.
   - **Stage 5 — `_merge_territory_prices(all_fuel_results, fx_rates, ctx, *, allow_jump_iso2) -> _TerritoryMergeOutcome`:** Pure single-threaded deterministic merge in `sorted(ALL_LOCKFILE_TERRITORY_ISO2S)` order using `(-_FEED_PRECEDENCE.get(r.feed_name, 0), r.feed_name)`, `fuel_prices_eu` `iso2 not in EU27_ISO2S` primary semantics, supplemental grade validation, and Tier 3 / retired-portal / lockfile fallback resolution.
   - **Stage 6 — `_finalize_and_persist_lockfile(...) -> FetchRunReport`:** Evaluates `evaluate_lockfile_staleness(preliminary_lock, ctx.now_dt.date())`, sorts alerts canonically via `_sort_alerts()` (`(severity, code, scope, detail)`), atomically writes lockfile if `write_lock`, and returns `FetchRunReport`.
3. **CRITICAL SEAM PRESERVATION:** Keep `with create_http_client(timeout=timeout, transport=transport) as client:` calling ONLY `(timeout=timeout, transport=transport)`!

#### `src/ets2_realism/cli.py`
**Analog:** `src/ets2_realism/cli.py:35-40,675-739,1591-1649`

**Exact target changes (`D-09`):**
- Import `DEFAULT_FETCH_MAX_WORKERS`, `MAX_FETCH_WORKERS` from `ets2_realism.fetch` (lines `35-40`).
- In `fetch_parser` (after `--timeout`, line `1638`):
  ```python
  fetch_parser.add_argument(
      "--max-workers",
      type=int,
      default=DEFAULT_FETCH_MAX_WORKERS,
      help=(
          f"Maximum concurrent HTTP fetch workers (1-{MAX_FETCH_WORKERS}; "
          f"default: {DEFAULT_FETCH_MAX_WORKERS})."
      ),
  )
  ```
- In `_handle_fetch()` (lines `683-706`):
  ```python
  max_workers = cast(int, args.max_workers)
  if isinstance(max_workers, bool) or not (1 <= max_workers <= MAX_FETCH_WORKERS):
      print(
          f"error: --max-workers must be between 1 and {MAX_FETCH_WORKERS}, got {max_workers!r}",
          file=sys.stderr,
      )
      return 1
  ```
  Forward `max_workers=max_workers` to `run_price_fetch(...)`.

---

### Plan `08-06`: Opt-In `@pytest.mark.live_network` Canaries & Live `ubuntu-latest` Triage (`FEED-05`, `FEED-03` Triage)

#### `pyproject.toml` & `tests/test_cli_scaffold.py`
**Analog:** `pyproject.toml:79-86` & `tests/test_cli_scaffold.py:154-157`
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = ["-ra", "--strict-markers", "-m", "not live_network"]
markers = [
    "local_ets2: tests requiring local ETS2 1.62.3.3s archives",
    "local_promods: tests requiring local ProMods or user map-combo archives",
    "live_network: opt-in live HTTPS canary tests against upstream FX/fuel/OSM endpoints (deselected by default)",
]
```

#### `tests/test_live_canaries.py` **(NEW)**
**Analog:** `tests/test_fetch_fx.py`, `tests/test_fetch_fuel.py`, `tests/test_audit_osm_speeds.py`

**Exact structure (`D-10`):**
- Module-level marker: `pytestmark = pytest.mark.live_network` (so `pytest` and `pytest tests/test_live_canaries.py` deselect 100% of tests by default; ONLY `pytest -m live_network` runs them!).
- Module-scoped fixture:
  ```python
  @pytest.fixture(scope="module")
  def live_client() -> Iterator[httpx.Client]:
      with create_http_client(timeout=20.0) as client:
          yield client
  ```
- **Test groups aligned strictly with post-PR `#1` active feed set (NO tests for the 5 retired Tier 2 portals!):**
  1. **Core FX Providers (Strict FAIL):** `fetch_frankfurter_v2`, `fetch_ecb_daily_xml`, `fetch_fawazahmed0_eur`, `fetch_cbr_daily_xml`, and `cross_validate_fx_rates(..., include_extended=True)` verifying `ok is True`, zero `fx_sanity_rejected`/`fx_divergence_rejected`/`fx_missing_rate` errors (including `IRR`, `VES`, `SYP`, `KPW` zero-alert pass!).
  2. **Active EU Tier 1 & `fuel_prices_eu` (Strict FAIL):** `fetch_ec_weekly_oil_bulletin` (27 EU states, `GR` not `EL`), `fetch_uk_desnz`, `fetch_no_ssb_09654`, `fetch_fr_economie`, `fetch_es_miteco`, `fetch_nl_cbs_80416ned` (recent date within 14d, not 2006!), `fetch_fuel_prices_eu` (`AU` + multi-grade `IT` + `"Data: fuel-prices.eu, CC BY 4.0"`), plus `fetch_it_mimit` (Strict FAIL locally, or diagnostic xfail if demoted from cloud CI per `D-07`).
  3. **Active Keyless Global Tier 1 (Strict FAIL / Triage-aligned):** `fetch_co_sicom`, `fetch_my_opendosm`, plus `fetch_ar_energia`, `fetch_br_anp`, `fetch_jp_meti` (aligned with `D-07` live `ubuntu-latest` triage outcome!).
  4. **Optional Keyed Feeds (Skip when env var unset; Strict FAIL + secret-leak check when set):** `de_tankerkoenig` (`TANKERKOENIG_API_KEY`), `us_eia_v2` (`EIA_API_KEY`), `kr_opinet` (`OPINET_API_KEY`), `cl_cne` (`CNE_API_TOKEN`).
  5. **Active Tier 2 Portals (`5` portals):**
     - `is_gasvaktin` (`IS`) and `ch_bfs_lik` (`CH`, BFS DAM `.xlsx`): **Strict FAIL**.
     - WAF-sensitive `md_anre`, `mk_erc`, `sa_aramco`: **Strict FAIL** on `tier2_selector_drift` or `tier2_encoding_error`; `pytest.xfail(reason=...)` **only** on transient `tier2_rate_limited` (`HTTP 403/429`).
  6. **Concurrent Pipeline Dry-Run (Strict FAIL):** `run_price_fetch(lock_path=tmp_path / "prices.lock.json", write_lock=False, max_workers=8)` completes in `< 90.0s`, `report.ok is True`, zero `error`-severity alerts, lockfile not created on disk.
  7. **OSM Speed Rules Canary (Strict FAIL):** `DEFAULT_WESTNORDOST_RULES_URL` returns HTTP 200 valid JSON containing core European keys (`DE`, `FR`, `GB`, `NO`, `PL`).

---

## 5. Monkeypatch Seam Preservation Map

Every monkeypatch seam observed in the existing test suite (verified via `git grep`):

| Test File & Line(s) | Patched Attribute | Required Signature / Behavior Preserved |
|---|---|---|
| `tests/test_fetch_fx.py:457-462, 485-505` | `ets2_realism.fetch.fx.create_http_client` | Stub accepts **only** `(*, timeout: float = 20.0, transport: httpx.BaseTransport | None = None)`. `run_fx_only_fetch()` MUST continue calling `create_http_client(timeout=timeout, transport=transport)` without extra kwargs! |
| `tests/test_fetch_pipeline.py:490-498, 1234-1239, 1496-1501, 1608-1613` | `ets2_realism.fetch.pipeline.create_http_client` | Stub accepts **only** `(*, timeout: float = 20.0, transport: httpx.BaseTransport | None = None)`. `run_price_fetch()` MUST continue calling `create_http_client(timeout=timeout, transport=transport)` without extra kwargs! |
| `tests/test_fetch_pipeline.py:1665-1672` | `ets2_realism.fetch.fx.create_http_client`, `ets2_realism.cli.resolve_bundled_path`, `ets2_realism.fetch.pipeline.resolve_bundled_path` | `--fx-only` MUST still short-circuit BEFORE calling `resolve_bundled_path(DEFAULT_BASELINE_REL)`! |
| `tests/test_fetch_pipeline.py:675-699` | `ets2_realism.fetch.pipeline.fetch_fuel_prices_eu` | Stub accepts `(_client: httpx.Client, *, sleep_fn: object = None)`. Stage 3 in `pipeline.py` MUST call module-level `fetch_fuel_prices_eu(client, sleep_fn=sleep_fn)` resolved dynamically at call time (never cached at import time, never passed unexpected kwargs!). |
| `tests/test_fetch_fx.py:506` | `ets2_realism.fetch.http.time.sleep` | Keep `sleeper = sleep_fn if sleep_fn is not None else time.sleep` referencing module-level `time.sleep` inside `fetch/http.py`. |
| `tests/test_fetch_fx.py:592` | `ets2_realism.cli.run_price_fetch` | Keep `cli._handle_fetch()` calling module-level `run_price_fetch(...)` inside `try/except` with `redact_url_secrets()` on stderr. |
| `tests/test_fetch_pipeline.py` (all tests) | `run_price_fetch(..., transport=httpx.MockTransport(...), sleep_fn=...)` | One shared `httpx.Client` wrapped in `_HostLimitedTransport(transport, max_per_host=2)` closes `transport` exactly once on `with` exit — NEVER instantiate per-worker `httpx.Client(transport=transport)`. |

---

## 6. Shared Patterns & Traps / Pitfalls Checklist

### Cross-Cutting Patterns
- **Strict Typing (`basedpyright` strict, Python 3.12):** Every file starts with `from __future__ import annotations`, uses `Final[...]` for constants, narrows `json.loads()` `object` via `isinstance` + `cast(dict[object, object], ...)`, and avoids importing private `httpx._client` internals.
- **`RUF022` `__all__` Ordering:** UPPER_CASE constants first (sorted alphabetically), then PascalCase classes (sorted alphabetically), then snake_case functions (sorted alphabetically).
- **Fault Isolation:** Every fuel collector catches `(HttpFetchError, httpx.HTTPError, ValueError, KeyError, ...)` and returns `RawFuelFeedResult(..., ok=False, error=redact_url_secrets(str(exc)))`. Tier 2 collectors run inside `_run_tier2_guarded()` mapping HTTP `403`/`429` -> `tier2_rate_limited`, decode failure -> `tier2_encoding_error`, schema/selector failure -> `tier2_selector_drift`, and transport/other errors -> `tier2_portal_outage`.
- **Canonical Determinism:** Every JSON output (`currencies.json`, `tier3_fuel_baselines.json`, `prices.lock.json`) is UTF-8 no-BOM LF with `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=False) + "\n"`. Alerts are sorted by `(severity, code, scope, detail)`.

### Traps & Pitfalls Checklist (All Empirically Verified)
1. **Pydantic `strict=True` + `tuple[str, ...]` Trap (`08-02`):** Under `ConfigDict(strict=True, frozen=True, extra="forbid")`, `tuple[str, ...]` rejects Python `list` in `model_validate()`. Use `excluded_providers: list[str] = Field(default_factory=list)` on `CurrencyMetadataEntry` and expose immutable `frozenset[str]` via `CURRENCY_EXCLUDED_PROVIDERS`.
2. **Canonical `currencies.json` Round-Trip Trap (`08-02`):** `tests/test_global_registry_expansion.py:118-121` asserts byte-exact equality against `registry.model_dump(mode="json")`. Re-serialize ALL 151 entries in `data/mappings/currencies.json` via `model_dump(mode="json")` so default `"excluded_providers": []` and `"regime_note": null` are present on every entry.
3. **`test_normalize_fx.py` HI-03 `SYP` Trap (`08-02`):** `test_healthy_global_fx_run_emits_zero_spurious_non_ecb_extended_alerts_hi03` (lines `755-787`) previously omitted `SYP` from `ff_rates` and asserted all non-ECB extended currencies come from `fawazahmed0`. Once `SYP` excludes `fawazahmed0`, `ff_rates` MUST include `SYP` (matching live `frankfurter_v2`) and assert `res.rates["SYP"].provider == "frankfurter_v2"`.
4. **`httpx.URL` `$filter` Encoding Trap (`08-03`):** Passing `params={"$filter": "Perioden ge '20261021'"}` encodes `$` -> `%24` and spaces -> `+`. Build the CBS StatLine OData v3 query string directly (`f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'{cutoff}'&$top=100"`) so literal `$filter` and `%20` are sent verbatim.
5. **`create_http_client` Monkeypatch Kwargs Trap (`08-01`, `08-05`):** 7 existing CLI tests monkeypatch `create_http_client` with `def _patched_create(*, timeout=20.0, transport=None)`. Keep `create_http_client()`'s new `max_connections` and `max_per_host` parameters optional with defaults (`24`/`2`) and do **NOT** pass them from `fetch/fx.py` or `fetch/pipeline.py`.
6. **`RU` Curated Tier 3 vs `baseline_1.62_seeded` & `data_date` Preservation Trap (`08-04`):**
   - `seed_initial_lockfile()` must check `tier3_baselines` BEFORE `baseline_eur_by_iso2` so `RU` resolves to `tier3_curated_baseline` (180d staleness window).
   - `fetch/pipeline.py` must upgrade `previous_entry.source == BASELINE_SEEDED_SOURCE` (when `t3_entry` exists) and `previous_entry.source in _RETIRED_TIER2_SOURCES` to curated Tier 3 (`t3_entry.verified_date`, zero `price_lockfile_retained`), **WITHOUT** overwriting `previous_entry.data_date` when `previous_entry.source` is ALREADY in `CURATED_TIER3_SOURCES` (`tests/test_fetch_pipeline.py:785` depends on preserving `"2026-11-15"` on repriced ProMods entries!).
   - Update `tests/test_global_registry_expansion.py:196-198` (`186` -> `187` with `RU`), `tests/test_normalize_fuel.py:259` (`RU` -> `TIER3_CURATED_BASELINE_SOURCE`), and `tests/test_fetch_pipeline.py:429` (remove `"RU"` from the `BASELINE_SEEDED_SOURCE` loop and assert `TIER3_CURATED_BASELINE_SOURCE`).
7. **Taint-Free `tier3_fuel_baselines.json` Notes (`08-04`):** Never put `"IEA"`, `"GlobalPetrolPrices"`, `"MyLPG"`, `"OpenStreetMap"`, `"ODbL"`, `"CC BY-SA"`, or `"CC BY-NC-ND"` in any `source_note` or `regime_note` — `tests/test_license_taint_gate.py` and `tests/test_global_registry_expansion.py:90-99` reject them immediately.
8. **NEVER Use `as_completed()` (`08-01`, `08-03`, `08-04`, `08-05`):** Always submit tasks in fixed canonical order and gather via `[fut.result() for fut in futures]` so `provider_statuses`, lockfile bytes, and alerts are 100% byte-identical across `max_workers=1..16` regardless of thread timing.
9. **`MockTransport.close()` Safety (`08-01`, `08-05`):** Share **one** `httpx.Client` wrapped in `_HostLimitedTransport` across all worker threads in a `run_price_fetch()` call; never create per-worker clients over a caller-supplied `transport`.
10. **`de_tankerkoenig` Sequential 5-City Loop (`08-03`, `08-05`):** Keep the 5-city loop inside `fetch_de_tankerkoenig()` strictly sequential on its single worker thread so `creativecommons.tankerkoenig.de` only ever sees 1 in-flight request at a time.
11. **`cli.py` Exit Codes (`08-05`):** Invalid `--max-workers` (`< 1` or `> 16`) must print a clear error to `sys.stderr` and return exit code `1` (matching `--timeout` at `cli.py:687-692`).
12. **`sa_aramco` Octane Number Capture Trap (`08-04`):** When scanning `extract_html_text(html)` blocks for `Gasoline 91`/`95`/`98`, never parse the octane digits (`91`, `95`, `98`) as the SAR/L price! Pair adjacent standalone numeric price blocks (e.g., `"2.18"` before/after `"Gasoline 91"`) or strip the label prefix (`Gasoline 95`) before extracting a price token, and explicitly skip `Kerosene`.

---

## Metadata

**Analog search scope:** `pyproject.toml`, `data/mappings/currencies.json`, `data/curated/tier3_fuel_baselines.json`, `state/prices.lock.json`, `src/ets2_realism/{normalize,fetch,publish,cli.py}`, `tests/`
**Files scanned:** 31 git-tracked source, data, config, and test files
**Pattern extraction date:** 2026-12-02
