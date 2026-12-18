# Nav&Go RD5 asset manifest

Required GitHub Release assets:
- E30_N25.rd5
- E30_N30.rd5
- E35_N25.rd5
- E35_N30.rd5

The Android app stores downloaded segments in its private `brouter/segments4` directory. RD5 road data is distinct from the MBTiles vector map.

Current state: automatic release discovery, asset validation, download, and local storage are implemented in the app. Full BRouter engine integration is still pending.
