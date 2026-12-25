---
created: 2026-12-20T22:54:00+03:00
title: Add 1-command local SteamCMD updater and optional Windows Task Scheduler automation in Phase 14
area: publish
resolves_phase: 14
files:
  - src/ets2_realism/cli/publish_cmd.py
  - docs/WORKSHOP_PUBLISHING.md
---

## Problem

The maintainer's primary Steam account (`76561198446171414`) is ~10 years old with Steam Guard Mobile Authenticator enabled and a large personal game library, so storing its password, `STEAM_SHARED_SECRET`, or `config.vdf` tokens in GitHub Actions secrets is unacceptable. While GitHub Actions cloud auto-publishing remains available as an opt-in path for contributors using a dedicated throwaway `$5+` bot account, the maintainer wants Friday publishing on their own PC to be effortless (1-click / 1-command, or hands-free via Windows Task Scheduler) with zero Steam secrets ever leaving the PC.

## Solution

In Phase 14 (alongside the opt-in cloud cutover path):
1. Add a 1-command local publishing workflow / CLI command (e.g., `ets2-realism publish local-sync` or a double-clickable Windows `.ps1`/`.cmd` wrapper) that:
   - Fetches or downloads the latest verified `phase-a-release-bundle` artifact from GitHub (or builds locally),
   - Runs `ets2-realism publish gate` (auto-pausing on any Core fuel/FX/validator anomaly),
   - Runs `ets2-realism publish steamcmd-prep` + `ets2-realism publish steamcmd-run` against the PC's locally cached `steamcmd.exe` login (one-time local Steam Guard approval on PC, zero passwords in scripts, zero secrets in GitHub),
   - Runs `ets2-realism publish finalize-ledger` and optionally commits/pushes the updated `state/published.json` + `CHANGELOG_{SUMMER,WINTER}.md`.
2. Document and provide a one-command / optional **Windows Task Scheduler** setup (and Desktop 1-click shortcut) in `docs/WORKSHOP_PUBLISHING.md` so Friday uploads can run automatically whenever the maintainer's PC is on, with zero cloud Steam secrets.
