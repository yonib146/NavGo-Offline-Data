# Nav&Go offline data packs

The Android app is designed to keep large datasets out of the APK. On first launch, the user downloads the map and transit database; both remain in app-private storage for offline use.

## Assets required in the latest GitHub Release

Publish all six files in the same release:

| Exact release asset name | Purpose | Current source file |
|---|---|---|
| `israel-map.mbtiles` | Offline vector map for MapLibre | `osm-2020-02-10-v3.11_asia_israel-and-palestine.mbtiles` |
| `offline_transit_db.db` | Stops, routes and scheduled departures | `offline_transit_db.db` |
| `E30_N25.rd5` | BRouter road segment | existing RD5 asset |
| `E30_N30.rd5` | BRouter road segment | existing RD5 asset |
| `E35_N25.rd5` | BRouter road segment | existing RD5 asset |
| `E35_N30.rd5` | BRouter road segment | existing RD5 asset |

The app reads the latest release from:

`https://api.github.com/repos/yonib146/NavGo-Offline-Data/releases/latest`

It uses the release metadata's `browser_download_url`, file size and SHA-256 digest. Do not rename the assets.

## Storage and first-launch behaviour

- `israel-map.mbtiles` is stored as `files/navgo-israel.mbtiles`.
- `offline_transit_db.db` is stored in Android's private databases directory.
- The RD5 segments are stored under `files/brouter/segments4/`.
- The map and transit DB are downloaded in parallel, written to temporary files, checked for size, SHA-256 (when GitHub provides it), and SQLite table structure, then installed.
- The map and transit database are not packaged inside the APK.
- Once installed, map display and timetable lookup work offline. Updates are user-triggered from Settings.

## Required upload action

The current `v1.0.0` release contains the four RD5 assets only. It does **not** yet contain `israel-map.mbtiles` or `offline_transit_db.db`. Upload those two binary assets to a new release, and include the four RD5 assets again in that same latest release so both downloaders continue to work.

## Download time

The source map and database total approximately 615 MiB before any transport compression. The installer downloads both in parallel. A three-minute ceiling cannot be guaranteed: it requires a sustained effective rate of roughly 3.5 MiB/s or better, plus server and device overhead.

## Licensing and attribution

The MBTiles map metadata identifies OpenStreetMap contributors and MapTiler. Preserve the required attribution and applicable ODbL terms when redistributing. GTFS-derived data may have separate source terms; retain the relevant Ministry of Transport attribution and update date with each published data pack.
