# Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-20
**Phase:** 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
**Areas discussed:** Steam account & auth mode, Payload layout & changenote, Anomaly gate & ledger contract, Spike cadence & verification

---

## Steam account & auth mode

| Option | Description | Selected |
|--------|-------------|----------|
| Dual-mode code, TOTP primary | Support both in publish/{totp,steamcmd}.py; spike runs STEAM_SHARED_SECRET TOTP first | ✓ |
| Dual-mode code, config.vdf primary | Support both in code; spike tests STEAM_CONFIG_VDF first | |
| TOTP only | Drop config.vdf fallback code completely | |

**User's choice:** Dual-mode code, TOTP primary (in code).
**Notes:** User then clarified they have only one Steam account (`76561198446171414`) with official phone Steam Guard enabled and live Workshop items already published there, and asked whether removing live items or creating a second `$5+` account was required. Explained tradeoffs (do NOT delete live Workshop items; no Steam "Workshop API key" exists; daily-updated mods use local SteamCMD or CI SteamCMD). User confirmed **Option 2 — Dual-mode code (local + optional CI spike)**: write all offline-tested `PUB-01`..`PUB-05` primitives supporting both local and optional cloud CI (`totp` and `config_vdf`) without requiring cloud secrets or running against live items.

---

## Payload layout & changenote

| Option | Description | Selected |
|--------|-------------|----------|
| Default universal/ dir + optional --layout zip | Match existing builder.py & SCS Uploader directly; let steamcmd-prep stage universal.zip when requested | ✓ |
| Default universal.zip + optional --layout dir | Pack 579 files into 2 files by default | |
| universal/ directory only | Skip zip packing entirely | |

**User's choice:** Default `universal/` dir + optional `--layout zip`.

| Option | Description | Selected |
|--------|-------------|----------|
| Plain-text summary from CHANGELOG_{EDITION}.md | Strip Markdown headings/backticks/bullets into clean Steam-safe text, truncate on line boundary with ellipsis <= 8,000 UTF-8 bytes | ✓ |
| One-line version + SHA + link | Ultra-short changenote pointing to GitHub Releases | |
| Raw Markdown section | Pass CHANGELOG_{EDITION}.md verbatim escaped for VDF | |

**User's choice:** Plain-text summary from `CHANGELOG_{EDITION}.md`, truncated on line boundary with ellipsis `<= 8,000` UTF-8 bytes.

| Option | Description | Selected |
|--------|-------------|----------|
| Expose layout input (dir default, zip option) in workshop-spike.yml | Lets you test both layouts against the hidden item without editing YAML | ✓ |
| Hardcode dir layout in workshop-spike.yml | Keep spike YAML minimal | |

**User's choice:** Expose `layout` input (`dir` default, `zip` option) in `workshop-spike.yml`.

---

## Anomaly gate & ledger contract

| Option | Description | Selected |
|--------|-------------|----------|
| Block when EC WOB & fallback both fail OR any Core country alert is error / ±25% jump | Avoids false pauses when a single primary feed hiccups but fallback succeeds | ✓ |
| Block on any eu_tier1_feeds_failed > 0 | Strictest outage policy | |
| Block only on Core error alerts or fetch.ok == false | Let fallback-recovered warnings pass | |

**User's choice:** Block when EC WOB & fallback both fail OR any Core country alert is `error` / `±25%` jump.

| Option | Description | Selected |
|--------|-------------|----------|
| Block on Core FX error alerts + Core fallback > 6 of 36 countries (>~15%) | Absorbs minor single-country holidays/maintenance while catching broad feed breakage | ✓ |
| Strict: block on any Core FX error or warning + Core fallback > 3 of 36 countries | Tighter safety margin | |
| Lenient: block only on Core FX error alerts (no Core fallback count cap) | Only stops on hard errors and ±25% jumps | |

**User's choice:** Block on Core FX `error` alerts + Core fallback `> 6` of `36` countries (`> ~15%`).

| Option | Description | Selected |
|--------|-------------|----------|
| Keep publish release --write-state intact for Phase A + add 4 new CLI subcommands | gate, steamcmd-prep, steamcmd-run, finalize-ledger | ✓ |
| Deprecate --write-state on publish release | Always require finalize-ledger | |

**User's choice:** Keep `publish release --write-state` intact + add 4 new CLI subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`).

| Option | Description | Selected |
|--------|-------------|----------|
| Exit 0=allow, 2=gate blocked, 1=runtime error | Matches baseline diff --fail-on-drift | ✓ |
| Exit 0=allow, 1=blocked or error | Simpler binary exit code | |

**User's choice:** Exit `0` = allow, `2` = gate blocked, `1` = runtime error.

---

## Spike cadence & verification

| Option | Description | Selected |
|--------|-------------|----------|
| workflow_dispatch only by default + commented-out daily cron block | Zero failed scheduled emails until workshop-sandbox secrets are configured | ✓ |
| Active daily cron (09:00 UTC) guarded by secrets check | Runs daily automatically once secrets are set | |
| Always-on daily cron (09:00 UTC) | Fails loudly if secrets missing | |

**User's choice:** `workflow_dispatch` only by default + commented-out daily cron block.

| Option | Description | Selected |
|--------|-------------|----------|
| Inputs: edition (summer/winter, default summer), layout (dir/zip, default dir), auth_mode (totp/config_vdf, default totp) | One clean workflow tests every combination | ✓ |
| Minimal inputs: layout (dir/zip) only | Always uploads summer and auto-picks totp | |

**User's choice:** Expose `edition`, `layout`, and `auth_mode` inputs in `workshop-spike.yml`.

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — add docs/WORKSHOP_PUBLISHING.md covering local Friday upload (GUI + local steamcmd), optional workshop-sandbox spike setup, and 421800/game.log checklist | Complete guide for both local and optional cloud spike workflows | ✓ |
| Keep it minimal — put only spike checklist in a Phase 13 verification markdown inside .planning/phases/ | No new doc under docs/ | |

**User's choice:** Add `docs/WORKSHOP_PUBLISHING.md`.

---

## the agent's Discretion

- Exact Pydantic field names and internal helper structure in `src/ets2_realism/publish/{vdf.py,totp.py,steamcmd.py,gate.py}` and `SteamCmdPublishReceipt`.
- Exact stdout/stderr redaction regex patterns and allowlisted diagnostic extractor in `publish/steamcmd.py`.
- Exact `publish/workflow_summary.py` formatter extension (if needed) for spike receipt step summaries.

## Deferred Ideas

None — discussion stayed within Phase 13 scope.
