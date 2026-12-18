# Nav&Go Offline Data – Project Status

This repository stores the BRouter road-segment release assets used by the Nav&Go Android project.

## Required release assets

The Android app expects these exact filenames in the latest GitHub Release:

| Asset | BRouter 5° × 5° tile |
|---|---|
| `E30_N25.rd5` | 30°E–35°E, 25°N–30°N |
| `E30_N30.rd5` | 30°E–35°E, 30°N–35°N |
| `E35_N25.rd5` | 35°E–40°E, 25°N–30°N |
| `E35_N30.rd5` | 35°E–40°E, 30°N–35°N |

BRouter segment filenames identify the south-west corner of each 5° tile. Adjacent tiles may be needed when a route crosses a tile boundary.

## App integration

The Android project now includes a downloader that:
- Reads the latest release from GitHub's Releases API.
- Checks that all four required RD5 assets are present.
- Downloads them to the app-private `brouter/segments4` directory.
- Checks the downloaded file sizes and writes through temporary files before finalizing.

The app also contains a separate OpenMapTiles MBTiles map for offline display. RD5 files are routing data, not visual map tiles.

**Important:** downloading and storing RD5 files does not itself calculate routes. The BRouter engine and its routing profiles still need to be bundled and connected before offline car, bicycle, and pedestrian routing is complete.

Public-transport planning uses the bundled static timetable database. It is labelled as scheduled data, not real-time arrival information.

## Updating releases

Publish all four required files as assets of a GitHub Release, preserving the exact filenames above. Keep large binary assets in Releases rather than committing them to Git history.

## Attribution

BRouter segments are derived from OpenStreetMap data. Retain applicable OpenStreetMap attribution and ODbL notices when redistributing. The bundled map metadata attributes OpenStreetMap contributors and MapTiler.
