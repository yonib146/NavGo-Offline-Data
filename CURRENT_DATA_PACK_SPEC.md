# Nav&Go offline data pack specification

The Android app downloads the map and transit database separately from the APK during first-run setup. BRouter road segments are a separate download from the app Settings screen.

## Required assets in the latest GitHub Release

The published v1.0.1 release contains all six assets:

1. navgo-offline-data.zip
   - ZIP root entry: israel-map.mbtiles
   - A legacy offline_transit_db.db entry may exist in this archive; the app ignores it.
2. navgo-transit-db.zip
   - ZIP root entry: offline_transit_db.db
3. E30_N25.rd5
4. E30_N30.rd5
5. E35_N25.rd5
6. E35_N30.rd5

The two ZIP assets are downloaded and validated by the Android first-run installer. The four RD5 assets are downloaded separately from Settings by the BRouter road-data installer. All RD5 assets must publish a GitHub sha256 digest; the app refuses to install a segment without it.

## Android installation behavior

On first launch, Nav&Go:
- Downloads the map and current transit-only database.
- Checks asset sizes and SHA-256 digests.
- Extracts only the expected root entries.
- Runs SQLite quick checks and verifies required tables and non-empty core transit tables.
- Installs the map and transit database with rollback backups.

When the user chooses the BRouter road-data download in Settings, Nav&Go:
- Downloads all four RD5 assets.
- Verifies the published size and SHA-256 digest for each segment.
- Keeps verified segments in app-private storage for offline routing.

BRouter routing profiles and lookups.dat are installed by the embedded routing engine when routing is requested.

Install locations:
- Map: files/navgo-israel.mbtiles
- Transit DB: private database file offline_transit_db.db
- RD5: files/brouter/segments4/
- BRouter profiles: files/brouter/profiles2/

Keep approximately 1.2 GiB free for a safe first installation, including temporary files. Actual download size depends on release assets and compression.

## Release status

Release v1.0.1 is published and contains both ZIP files and all four RD5 files:
https://github.com/yonib146/NavGo-Offline-Data/releases/tag/v1.0.1

The Android metadata endpoint is:
https://api.github.com/repos/yonib146/NavGo-Offline-Data/releases/latest

## Attribution and licensing

Preserve OpenStreetMap/MapTiler map attribution and applicable ODbL terms. Preserve Ministry of Transport attribution and source dates. RD5 segments are derived from OpenStreetMap data; retain applicable attribution and ODbL notices.
