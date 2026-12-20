# Nav&Go offline data pack specification

The Android app downloads the map, transit database, and BRouter road segments separately from the APK.

## Required assets in the latest GitHub Release

The latest published release must contain **six assets**:

1. `navgo-offline-data.zip`
   - ZIP root entry: `israel-map.mbtiles`
   - A legacy `offline_transit_db.db` entry may exist in this archive; the app ignores it.
2. `navgo-transit-db.zip`
   - ZIP root entry: `offline_transit_db.db`
3. `E30_N25.rd5`
4. `E30_N30.rd5`
5. `E35_N25.rd5`
6. `E35_N30.rd5`

The two ZIP assets are downloaded and validated by the Android installer. The four RD5 assets are downloaded by the BRouter road-data installer. All RD5 assets must publish a GitHub `sha256:` digest; the app refuses to install an RD5 segment without it.

## Android installation behavior

On first launch, Nav&Go:
- Downloads the map and current transit-only database.
- Checks asset sizes and SHA-256 digests when provided.
- Extracts only the expected root entries.
- Runs SQLite quick checks and verifies required tables and non-empty core transit tables.
- Installs the map and transit database with rollback backups.
- Downloads and verifies all four RD5 segments.
- Installs BRouter routing profiles and `lookups.dat` in app-private storage.

Install locations:
- Map: `files/navgo-israel.mbtiles`
- Transit DB: private database file `offline_transit_db.db`
- RD5: `files/brouter/segments4/`
- BRouter profiles: `files/brouter/profiles2/`

Keep approximately 1.2 GiB free for a safe first installation, including temporary files. Actual download size depends on the release assets and compression.

## Release status

The existing `v1.0.0` release contains `navgo-offline-data.zip` and the four RD5 files, but it does not contain `navgo-transit-db.zip`. The automated `v1.0.1` build is responsible for publishing both ZIP files together with the four RD5 assets.

The Android metadata endpoint is:
`https://api.github.com/repos/yonib146/NavGo-Offline-Data/releases/latest`

Stable download pattern:
`https://github.com/yonib146/NavGo-Offline-Data/releases/latest/download/navgo-transit-db.zip`

## Attribution and licensing

Preserve OpenStreetMap/MapTiler map attribution and applicable ODbL terms. Preserve Ministry of Transport attribution and the timetable data date. RD5 segments are derived from OpenStreetMap data; retain applicable attribution and ODbL notices.
