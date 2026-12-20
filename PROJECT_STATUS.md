# Nav&Go Offline Data — Project Status

This repository publishes the offline map, transit database, and BRouter RD5 segments used by the Nav&Go Android app.

## Current release

**v1.0.1 is published and complete.** The release contains all six required assets:
- navgo-offline-data.zip
- navgo-transit-db.zip
- E30_N25.rd5
- E30_N30.rd5
- E35_N25.rd5
- E35_N30.rd5

Release: https://github.com/yonib146/NavGo-Offline-Data/releases/tag/v1.0.1

The automated workflow successfully downloaded the official Ministry of Transport production GTFS and TripIdToDate feeds, built and validated the SQLite database, created both ZIP archives, and published the release:
https://github.com/yonib146/NavGo-Offline-Data/actions/runs/50664363417

## Android integration

The companion Android project:
- Downloads the map and transit-only ZIP assets during first-run setup.
- Validates sizes, SHA-256 digests, ZIP contents, SQLite integrity and required non-empty tables.
- Installs map and timetable files outside the APK.
- Offers a separate Settings action to download all four RD5 assets with SHA-256 verification.
- Embeds BRouter 1.7.10, installs routing profiles and lookups.dat into app-private storage.
- Uses GTFS trip shapes to draw public-transport ride geometry on MapLibre.
- Plans static-timetable public-transport itineraries with up to two transfers and nearby-stop walking connectors. When RD5 data and the pedestrian profile are available, BRouter calculates walking path geometry between transfer stops.

RD5 files are routing data, not visual map tiles. BRouter profiles are separate from RD5 segments.

## Data build

The automated workflow downloads official production GTFS and TripIdToDate feeds, builds the SQLite database, validates it, creates both ZIP assets, and publishes a release. The builder processes GTFS calendar and calendar_dates service rules when present.

## Known app limitations

- Public-transport timetables are static; real-time delays and vehicle positions are not included.
- Walking connectors are currently based on nearby stop coordinates (up to 250 m straight-line distance); the pedestrian route geometry is computed by BRouter when the relevant RD5 data is installed. Real-world route and accessibility validation is still required.
- Rav-Kav NFC currently selects the Calypso application only; balance, contracts, and trip history are not decoded.
- A successful CI build does not replace real-device tests of GPS, map rendering, NFC, phone dialer behavior, and route quality.
- A signed release build and distribution checks remain separate from the debug APK.

## Attribution

BRouter segments are derived from OpenStreetMap data. Retain applicable OpenStreetMap attribution and ODbL notices. The bundled map metadata attributes OpenStreetMap contributors and MapTiler. Ministry of Transport data attribution and source dates must also be preserved.
