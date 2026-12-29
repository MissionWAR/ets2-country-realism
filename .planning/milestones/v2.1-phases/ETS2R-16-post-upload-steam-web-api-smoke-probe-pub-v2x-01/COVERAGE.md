# Phase 16: Steam Web API Coverage Matrix (`ISteamRemoteStorage` / Workshop Visibility)

**Phase:** ETS2R-16 — Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)
**External API Surface:** Steam Web API Workshop / Remote Storage endpoints (`https://api.steampowered.com/`)
**Policy:** Read-only, unauthenticated single-item public `time_updated` visibility probe only; zero Steam Web API keys (`STEAM_WEB_API_KEY`), zero mutations, and strict exact-URL allowlist enforcement (D-05).

| capability | decision | reason |
| --- | --- | --- |
| `ISteamRemoteStorage/GetPublishedFileDetails/v1/` | INTEGRATE | Unauthenticated single-item POST returning `result` and `time_updated` for pre-upload baseline and post-upload smoke probing (D-05..D-09). |
| `ISteamRemoteStorage/GetCollectionDetails/v1/` | OPT-OUT | Out of scope — ETS2 Country Realism publishes individual Workshop items, not Steam collections. |
| `ISteamRemoteStorage/GetUGCFileDetails/v1/` | OPT-OUT | Out of scope — requires authenticated key and inspects raw UGC blobs rather than Workshop item `time_updated` metadata. |
| `IPublishedFileService/GetDetails/v1/` | OPT-OUT | Out of scope — requires `STEAM_WEB_API_KEY`; Phase 16 stays strictly unauthenticated to preserve zero-cloud-secret security boundaries. |
| `IPublishedFileService/QueryFiles/v1/` | OPT-OUT | Out of scope — requires `STEAM_WEB_API_KEY` and searches Workshop listings rather than verifying a known `publishedfileid`. |
| `IPublishedFileService/GetUserFiles/v1/` | OPT-OUT | Out of scope — requires `STEAM_WEB_API_KEY` and author SteamID enumeration; single-item ID is already known from VDF/CLI. |
| `IPublishedFileService/UpdateVisibility` / Workshop mutations | OPT-OUT | Out of scope — smoke probe is strictly read-only; all item updates run exclusively through sanitized native SteamCMD `workshop_build_item`. |
