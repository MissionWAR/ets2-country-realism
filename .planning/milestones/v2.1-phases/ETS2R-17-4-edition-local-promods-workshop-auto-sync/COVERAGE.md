# Phase 17: External API & Remote Surface Coverage Matrix

**Phase:** ETS2R-17 — 4-Edition Local ProMods Workshop Auto-Sync (`PMSYNC-01`..`PMSYNC-05`)
**External Surfaces:** Steam Web API read-only visibility probe (`https://api.steampowered.com/`), local SteamCMD `workshop_build_item`, and GitHub Releases (`gh release download snapshots-latest`).
**Policy:** Zero cloud secrets, zero `STEAM_WEB_API_KEY` (blocked in `scripts/local_workshop_sync.ps1` `$forbiddenKeys`), read-only unauthenticated smoke probe, fail-closed `SHA256SUMS.txt` verification, and strict local-only ProMods Option C IP isolation (`D-05`, `D-10`, `D-11`, `D-15`).

| capability | decision | reason |
| --- | --- | --- |
| `ISteamRemoteStorage/GetPublishedFileDetails/v1/` | INTEGRATE | Forwarded via `run_steamcmd_publish()` for ProMods Summer/Winter post-upload `time_updated` smoke probes; strictly read-only and unauthenticated (D-04, D-14). |
| `gh release download snapshots-latest` (Tier 3) | INTEGRATE | Read-only snapshot + `SHA256SUMS.txt` fallback strictly for standalone `--promods-only`; verified fail-closed via `verify_snapshot_file()` (D-10, D-11). |
| Local SteamCMD `workshop_build_item` (`promods`) | INTEGRATE | Local cached-login upload using strict 4-key update VDFs staged outside `contentfolder` after `profile="promods"` Offline SCS Validation (D-03, D-06). |
| `IPublishedFileService/*` authenticated endpoints | OPT-OUT | Out of scope — require `STEAM_WEB_API_KEY`; Phase 17 enforces zero-secret boundaries (`$forbiddenKeys` blocks `steam_web_api_key` and `web_api_key`, D-15). |
| `ISteamRemoteStorage/GetCollectionDetails` & `GetUGCFileDetails` | OPT-OUT | Out of scope — Phase 17 syncs individual Workshop items and does not manage Steam collections or authenticated raw UGC blobs. |
| GitHub Actions ProMods publishing & Release write APIs | OPT-OUT | Prohibited by Option C IP boundary and ProMods EULA — ProMods runs strictly locally and never enters GitHub Actions or tracked `state/published.json` (D-05, D-08). |
| ProMods remote download / scraping endpoints | OPT-OUT | Prohibited by ProMods EULA — maintainer supplies local ProMods archives via `--mod-dir` / `ETS2_MOD_DIR`; zero network fetches of ProMods assets. |
