# Nav&Go offline data manifest

The latest published GitHub Release is **v1.0.1** and contains all six assets required by the Android application.

| Asset | Size (bytes) | SHA-256 |
|---|---:|---|
| navgo-offline-data.zip | 588296651 | 886f095e361038d9a8cdc36342aa482965505e7cf50044ade32ec9615a14d3cd |
| navgo-transit-db.zip | 468868024 | ff3aae877d7b28ba1c9c01875592e67880288172544664d84803b84f1b20d0d2 |
| E30_N25.rd5 | 13964420 | 9c6f76cd399a33bb5bc7f516448554572f3f49e92120d0c1f2f9fce41d9fc272 |
| E30_N30.rd5 | 30754635 | 9ab3c6cb90c3a0d6ea60c93e379555e7c4c398051e692dede6bd0ec03e7b4fcb |
| E35_N25.rd5 | 3089956 | 62e2df306bc60a6d10332f2c03069b6a2e48eeef5f26697fd01ce8117611f6b9 |
| E35_N30.rd5 | 27649195 | 8c55e8d299ba8d3bada9100df60f8d8f7a071bf349e24e19013d5e9ee2bc20a9 |

RD5 segment filenames identify the south-west corner of each 5° tile. Adjacent tiles may be needed when a route crosses a tile boundary.

## Android integration

The companion Nav&Go Android project:
- Downloads the map and transit-only ZIP assets during first-run setup.
- Validates asset sizes and SHA-256 digests, ZIP entries, SQLite integrity and required non-empty tables.
- Installs the map and transit database outside the APK.
- Provides a separate Settings action to download and verify all four RD5 assets into the app-private BRouter segment directory.
- Embeds the BRouter 1.7.10 routing engine and installs routing profiles and lookups into app-private storage.
- Imports GTFS shapes for public-transport map geometry.
- Plans static-timetable public-transport itineraries, including up to two transfers and nearby-stop walking connectors. BRouter computes pedestrian geometry when the required RD5 data is installed.

The RD5 files are routing data, not visual map tiles. BRouter profiles are separate from RD5 segments.

## Release build

The v1.0.1 data workflow completed successfully after downloading official production GTFS and TripIdToDate feeds, building and validating the SQLite database, creating both ZIP packages, and publishing the six release assets.

Workflow: https://github.com/yonib146/NavGo-Offline-Data/actions/runs/50664363417
Release: https://github.com/yonib146/NavGo-Offline-Data/releases/tag/v1.0.1

## Attribution

Preserve OpenStreetMap/MapTiler map attribution and applicable ODbL terms. Preserve Ministry of Transport attribution and the timetable data date. RD5 segments are derived from OpenStreetMap data; retain applicable attribution and ODbL notices.
