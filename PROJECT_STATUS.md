# Nav&Go Offline Data — Project Status

This repository publishes the offline map, transit database, and BRouter RD5 segments used by the Nav&Go Android app.

## Required release assets

The latest GitHub Release must contain six assets:

| Asset | Purpose |
|---|---|
| `navgo-offline-data.zip` | Offline map archive; root entry `israel-map.mbtiles` |
| `navgo-transit-db.zip` | Current GTFS-derived database; root entry `offline_transit_db.db` |
| `E30_N25.rd5` | BRouter road segment |
| `E30_N30.rd5` | BRouter road segment |
| `E35_N25.rd5` | BRouter road segment |
| `E35_N30.rd5` | BRouter road segment |

BRouter segment filenames identify the south-west corner of each 5° tile. Adjacent tiles may be needed when a route crosses a tile boundary.

## Android integration

The companion Android project:
- Downloads the map and transit-only ZIP assets during first-run setup.
- Validates ZIP contents, SQLite structure, and SHA-256 digests when available.
- Installs map and timetable files outside the APK.
- Downloads all four RD5 assets and requires their published SHA-256 digests to match.
- Includes the BRouter routing core and installs its profiles plus `lookups.dat` into app-private storage.
- Uses GTFS trip shapes to draw public-transport ride geometry on MapLibre.
- Plans public-transport itineraries from static timetables, with up to two transfers in the current search implementation.

RD5 files are routing data, not visual map tiles. BRouter profiles are separate from RD5 segments.

## Data build

The automated workflow downloads the official Ministry of Transport production GTFS feed and TripIdToDate feed, builds the SQLite database, validates it, creates both ZIP assets, and publishes a release. The current builder reads `calendar_dates.txt` and applies added/removed service exceptions to the generated service calendar.

The build is not considered complete until the release contains both ZIP assets and all four RD5 files.

## Known app limitations

- Public-transport timetables are static; real-time delays and vehicle positions are not included.
- Transfers between different stop IDs and full pedestrian pathfinding between stops still need additional work and validation.
- Rav-Kav NFC currently selects the Calypso application only; balance, contracts, and trip history are not decoded.
- A full Android Gradle build and real-device route/NFC tests are required before a stable release.

## Attribution

BRouter segments are derived from OpenStreetMap data. Retain applicable OpenStreetMap attribution and ODbL notices. The bundled map metadata attributes OpenStreetMap contributors and MapTiler. Ministry of Transport data attribution and source dates must also be preserved.
