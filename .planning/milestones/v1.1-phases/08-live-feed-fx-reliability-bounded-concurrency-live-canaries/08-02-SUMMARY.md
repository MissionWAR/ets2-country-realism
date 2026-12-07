---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "02"
subsystem: normalize-fx
tags:
  - fx
  - currencies
  - pydantic
  - dual-regime
  - clean-room
requires: []
provides:
  - "CurrencyMetadataEntry validated excluded_providers (list[str]) and regime_note fields"
  - "KNOWN_FX_PROVIDERS and immutable CURRENCY_EXCLUDED_PROVIDERS exported from normalize/currencies.py and normalize/__init__.py"
  - "Canonically re-serialized data/mappings/currencies.json with live-verified IRR, VES, SYP, and KPW envelopes"
  - "Pre-sanity excluded_providers skipping and intentional single-source promotion in normalize/fx.py"
affects:
  - src/ets2_realism/normalize/currencies.py
  - src/ets2_realism/normalize/fx.py
  - src/ets2_realism/normalize/__init__.py
  - data/mappings/currencies.json
  - tests/test_normalize_fx.py
  - tests/test_global_registry_expansion.py
tech-stack:
  added: []
  patterns:
    - "Pydantic v2 ConfigDict(strict=True, frozen=True, extra='forbid') with list[str] model field + immutable module-level frozenset[str] lookup"
    - "Pre-sanity provider exclusion with intentional single-source promotion preserving 10% convertible cross-validation"
key-files:
  created: []
  modified:
    - data/mappings/currencies.json
    - src/ets2_realism/normalize/currencies.py
    - src/ets2_realism/normalize/fx.py
    - src/ets2_realism/normalize/__init__.py
    - tests/test_normalize_fx.py
    - tests/test_global_registry_expansion.py
decisions:
  - "Used list[str] = Field(default_factory=list) on CurrencyMetadataEntry (instead of tuple[str, ...]) so strict=True accepts both model_validate() and model_validate_json(), while exposing immutable CURRENCY_EXCLUDED_PROVIDERS: Final[dict[str, frozenset[str]]]."
  - "Enforced KNOWN_FX_PROVIDERS allowlist, duplicate/sort checks, and pinned/core tier exclusion prohibition inside CurrencyMetadataEntry validators to preserve Core/EUR cross-validation invariants (T-08-04)."
  - "Canonically re-serialized all 151 currencies in data/mappings/currencies.json via CurrencyRegistry.model_dump(mode='json') with verified_date='2026-12-02' and clean-room taint-free regime_note strings."
metrics:
  duration: "~8m"
  completed: "2026-12-02"
status: complete
actuals:
  tokens: 17403
  tasks: 3
  commits: 0
  plan_head_before: "9530f2434e0af35de84ffed6de4397669cc80605"
  plan_head_after: "9530f2434e0af35de84ffed6de4397669cc80605"
---

# Phase 8 Plan 02: Extended FX Sanity Envelopes & Dual-Regime `excluded_providers` Summary

Extended `CurrencyMetadataEntry` with validated `excluded_providers` and `regime_note`, updated `IRR`/`VES`/`SYP`/`KPW` envelopes in canonically re-serialized `data/mappings/currencies.json`, and updated `_validate_single_currency()` to skip excluded providers before sanity checks and promote intentional single-source validators cleanly while keeping the 10% convertible-currency cross-validation gate unchanged.

## Tasks Completed

1. **Task 1 (Tracer, TDD): `CurrencyMetadataEntry` schema, `CURRENCY_EXCLUDED_PROVIDERS` export, and canonical `currencies.json` update**
   - Added `KNOWN_FX_PROVIDERS: Final[frozenset[str]] = frozenset({"frankfurter_v2", "ecb_xml", "fawazahmed0", "cbr_xml"})` to `src/ets2_realism/normalize/currencies.py`.
   - Added `excluded_providers: list[str] = Field(default_factory=list)` and `regime_note: str | None = Field(default=None, min_length=1)` to `CurrencyMetadataEntry` with `@field_validator("excluded_providers")` rejecting unknown providers, duplicates, and unsorted lists, plus a model validator guard forbidding non-empty `excluded_providers` on `tier in {"pinned", "core"}`.
   - Exported `CURRENCY_EXCLUDED_PROVIDERS: Final[dict[str, frozenset[str]]]` (`{"KPW": frozenset({"frankfurter_v2"}), "SYP": frozenset({"fawazahmed0"})}`) from `src/ets2_realism/normalize/currencies.py` and re-exported `CURRENCY_EXCLUDED_PROVIDERS` and `KNOWN_FX_PROVIDERS` from `src/ets2_realism/normalize/__init__.py` in strict `RUF022` `__all__` order.
   - Updated `IRR` (`2140000.0`, `[400000.0, 6000000.0]`), `VES` (`1012.0`, `[200.0, 5000.0]`), `SYP` (`135.0`, `[70.0, 350.0]`, `excluded_providers=["fawazahmed0"]`), and `KPW` (`985.0`, `[500.0, 2500.0]`, `excluded_providers=["frankfurter_v2"]`) with `verified_date="2026-12-02"` and clean-room taint-free `regime_note` strings, canonically re-serializing all 151 entries in `data/mappings/currencies.json` via `model_dump(mode="json")` (`indent=2, sort_keys=True, ensure_ascii=False`, UTF-8 no-BOM LF).
   - Updated `tests/test_global_registry_expansion.py` with schema validation tests (dict + JSON) and updated `IRR`/`VES`/`SYP`/`KPW` assertions.

2. **Task 2 (Auto, TDD): Pre-sanity `excluded_providers` filtering and intentional single-source promotion in `normalize/fx.py`**
   - Updated `_validate_single_currency()` in `src/ets2_realism/normalize/fx.py` to consult `CURRENCY_EXCLUDED_PROVIDERS` before `_extract_provider_rate()` for both `PRIMARY_FX_PROVIDER` and validator chain candidates.
   - Treated currencies with excluded primary/validator providers as intentional single-source extended currencies (`is_single_source_extended = is_extended and (currency not in _ALL_ECB_COVERED or bool(excluded))`), promoting non-excluded live validators (`KPW -> fawazahmed0`) with `fallback_used=False` and zero `fx_primary_fallback` / `fx_validator_unavailable` alerts.
   - Preserved `DIVERGENCE_REJECT_PCT` (10%) and all Core / convertible cross-validation checks unchanged.
   - Updated `tests/test_normalize_fx.py` (line 706 `SYP` reference `135.0`, HI-03 `ff_rates` `SYP` lockstep update, new `test_dual_regime_excluded_providers_syp_kpw_and_updated_irr_ves_bands`, and `test_convertible_10pct_divergence_and_non_excluded_syp_poisoning_remain_strict`).

3. **Task 3 (Auto, TDD): Last-resort fallback guard and offline AST DAG / taint / fuel verification**
   - Added `test_excluded_provider_is_never_selected_even_on_last_resort_fallback` in `tests/test_normalize_fx.py` proving excluded providers for `KPW` and `SYP` are never used even when non-excluded feeds are missing or out-of-band (both fall back cleanly to curated reference rates with `fallback_used=True`).
   - Verified offline AST DAG isolation (`tests/test_cli_scaffold.py`), clean-room license taint hygiene (`tests/test_license_taint_gate.py`), and fuel/totem normalization (`tests/test_normalize_fuel.py`).

## TDD Gate Compliance

- **Task 1:** RED verified via `pytest tests/test_global_registry_expansion.py -x` (`AssertionError` on `IRR` `45500.0 != 2140000.0`) before editing `currencies.py` / `__init__.py` / `currencies.json`; GREEN verified (`35 passed`).
- **Task 2:** RED verified via `pytest tests/test_normalize_fx.py -x` (`AssertionError`: `KPW` `fx_sanity_rejected` on `frankfurter_v2=142.49`) before editing `fx.py`; GREEN verified (`70 passed` across `test_normalize_fx.py` + `test_global_registry_expansion.py`).
- **Task 3:** Added last-resort fallback regression test (`test_excluded_provider_is_never_selected_even_on_last_resort_fallback`); verified `71 passed` across `test_normalize_fx.py` + `test_global_registry_expansion.py` and `56 passed` across `test_cli_scaffold.py` + `test_license_taint_gate.py` + `test_normalize_fuel.py`.

## Verification Results

- `uv run --offline ruff check src/ets2_realism/normalize/currencies.py src/ets2_realism/normalize/fx.py src/ets2_realism/normalize/__init__.py tests/test_normalize_fx.py tests/test_global_registry_expansion.py` → **All checks passed!** (0 errors)
- `uv run --offline ruff format --check src/ets2_realism/normalize/currencies.py src/ets2_realism/normalize/fx.py src/ets2_realism/normalize/__init__.py tests/test_normalize_fx.py tests/test_global_registry_expansion.py` → **5 files already formatted** (0 diffs)
- `uv run --offline basedpyright src/ets2_realism/normalize/currencies.py src/ets2_realism/normalize/fx.py src/ets2_realism/normalize/__init__.py tests/test_normalize_fx.py tests/test_global_registry_expansion.py` → **0 errors, 0 warnings, 0 notes**
- `uv run --offline python -u -m pytest tests/test_normalize_fx.py tests/test_global_registry_expansion.py -q --tb=short` → **71 passed in 2.04s**
- `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_license_taint_gate.py tests/test_normalize_fuel.py -q --tb=short` → **56 passed in 13.35s**

## Deviations from Plan

- **Parallel Wave 1 commit & state deferral (per orchestrator instructions):** No `git add` / `git commit` commands were run and `STATE.md`/`ROADMAP.md`/`REQUIREMENTS.md` were left untouched because Wave 1 sibling `08-01` executed concurrently on disjoint `fetch/` files; git commits and planning state updates are deferred to the Wave 1 orchestrator.
- **No code or design deviations:** All `must_haves` truths, D-04 FX envelopes, clean-room JSON formatting, and threat model mitigations (`T-08-04`, `T-08-05`, `T-08-SC`) were implemented exactly as specified.

## Known Stubs

None.

## Self-Check: PASSED

- All 6 modified files exist and pass `ruff check`, `ruff format --check`, `basedpyright`, and `pytest` with 0 errors and 0 warnings.
- `data/mappings/currencies.json` passes byte-exact canonical JSON round-trip and clean-room taint checks across all 151 currencies.
- Zero files outside the 6 plan files + `08-02-SUMMARY.md` were modified by this agent.
