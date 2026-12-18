# Nav&Go compressed offline data pack

This document supersedes the earlier two-file upload proposal.

## One required data asset

Upload one binary asset to the latest release:

- **Asset filename:** `navgo-offline-data.zip`
- **ZIP root entries (exact names):**
  - `israel-map.mbtiles`
  - `offline_transit_db.db`

The Android app downloads this archive from the latest release, reports byte/percentage progress, verifies its GitHub SHA-256 digest when supplied, extracts only the two expected root files, validates the SQLite tables, then installs the files into app-private storage. The APK does not contain either dataset.

## Latest release must contain all six assets

The same latest release must contain:
1. `navgo-offline-data.zip`
2. `E30_N25.rd5`
3. `E30_N30.rd5`
4. `E35_N25.rd5`
5. `E35_N30.rd5`

The list above is five assets total (one ZIP plus four RD5 segments).

The app uses the GitHub Releases API:
`https://api.github.com/repos/yonib146/NavGo-Offline-Data/releases/latest`

## Current hosting status

The currently published `v1.0.0` release contains the four RD5 segments only. It does not yet contain `navgo-offline-data.zip`. Publish a new release (for example `v1.1.0`) with the ZIP and all four RD5 files before expecting first-run map/timetable download to succeed.

## Expected download size and time

The compressed pack built from the current source datasets is approximately 256 MiB. A three-minute download needs at least about 1.42 MiB/s (roughly 12 Mbps) sustained, plus server/device overhead. The app downloads one archive and therefore avoids a separate network round trip for each dataset. Actual time cannot be guaranteed on every network.

## Installed file locations

- Map: `files/navgo-israel.mbtiles`
- Transit database: Android private databases directory as `offline_transit_db.db`
- RD5 segments: `files/brouter/segments4/`

Keep the data attribution and source licence notices with the release. The map metadata attributes OpenStreetMap contributors and MapTiler; preserve applicable ODbL terms. Preserve Ministry of Transport attribution and the source timetable update date for the GTFS-derived database.
