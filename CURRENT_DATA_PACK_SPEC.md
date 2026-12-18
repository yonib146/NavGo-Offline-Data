# Single compressed Nav&Go data pack (current app format)

This is the current format used by the Android source in the companion project.

## Required release asset

Upload one binary asset to the latest release:

- Name: `navgo-offline-data.zip`
- ZIP root entry: `israel-map.mbtiles`
- ZIP root entry: `offline_transit_db.db`

The Android app downloads this archive from the GitHub Releases API, shows percentage progress, checks the release-provided SHA-256 digest when present, extracts only the two expected root entries, validates both SQLite databases, and installs them in app-private storage. Neither dataset is packaged in the APK.

## The latest release must retain the four RD5 files too

- `E30_N25.rd5`
- `E30_N30.rd5`
- `E35_N25.rd5`
- `E35_N30.rd5`

Therefore the latest release must contain five assets total: one ZIP plus four RD5 files.

## Current release status

The currently published `v1.0.0` release has the four RD5 assets, but not `navgo-offline-data.zip`. A new release must be published with the ZIP and all four RD5 files. The app's fixed metadata endpoint is:

`https://api.github.com/repos/yonib146/NavGo-Offline-Data/releases/latest`

A stable browser download address for the archive, after publication, is:

`https://github.com/yonib146/NavGo-Offline-Data/releases/latest/download/navgo-offline-data.zip`

## Size / performance

The current source pack is approximately 256 MiB. The app downloads one file and installs it locally. A three-minute target requires roughly 12 Mbps sustained throughput, before overhead; no app can guarantee that on every network.

## Install locations

- Map: `files/navgo-israel.mbtiles`
- Transit DB: private database file `offline_transit_db.db`
- RD5: `files/brouter/segments4/`

Preserve OpenStreetMap/MapTiler map attribution and applicable ODbL terms. Preserve the source Ministry of Transport attribution and timetable data date.
