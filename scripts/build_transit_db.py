#!/usr/bin/env python3
"""Build Nav&Go's SQLite transit database from Israel MOT production GTFS feeds."""
import csv
import datetime as dt
import io
import os
import sqlite3
import zipfile
from collections import defaultdict

GTFS_ZIP = os.environ.get("GTFS_ZIP", "source/israel-public-transportation.zip")
TRIP_ZIP = os.environ.get("TRIP_ZIP", "source/TripIdToDate.zip")
OUT = os.environ.get("DB_OUT", "offline_transit_db.db")
BATCH = 50000


def member_name(archive, wanted=None):
    members = [n for n in archive.namelist() if not n.endswith("/")]
    if wanted:
        return next((n for n in members if n.rsplit("/", 1)[-1].lower() == wanted.lower()), None)
    return members[0] if members else None


def iter_rows(path, wanted=None):
    with zipfile.ZipFile(path) as archive:
        name = member_name(archive, wanted)
        if not name:
            return
        with archive.open(name) as raw:
            sample = raw.read(8192).decode("utf-8-sig", errors="replace")
            raw.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            except csv.Error:
                dialect = csv.excel
            with io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace", newline="") as text:
                yield from csv.DictReader(text, dialect=dialect)


def rows(path, wanted):
    return list(iter_rows(path, wanted))


def value(row, *keys, default=""):
    lookup = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    for key in keys:
        item = lookup.get(key.lower())
        if item is not None and str(item).strip():
            return str(item).strip()
    return default


def minutes(text):
    if not text:
        return -1
    parts = text.strip().split(":")
    if len(parts) < 2:
        return -1
    try:
        return int(parts[0]) * 60 + int(parts[1])
    except ValueError:
        return -1


def iso_date(text):
    text = (text or "").strip()
    if not text:
        return ""
    for fmt in ("%Y%m%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(text[:19], fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def insert_batch(cur, sql, batch):
    if batch:
        cur.executemany(sql, batch)
        batch.clear()


def main():
    if os.path.exists(OUT):
        os.remove(OUT)

    stops = rows(GTFS_ZIP, "stops.txt")
    routes = rows(GTFS_ZIP, "routes.txt")
    trips = rows(GTFS_ZIP, "trips.txt")
    calendars = rows(GTFS_ZIP, "calendar.txt")
    exceptions = rows(GTFS_ZIP, "calendar_dates.txt")
    if not stops or not routes or not trips:
        raise SystemExit("GTFS is missing stops.txt, routes.txt, or trips.txt")

    con = sqlite3.connect(OUT)
    cur = con.cursor()
    cur.executescript("""
      PRAGMA journal_mode=OFF;
      PRAGMA synchronous=OFF;
      PRAGMA temp_store=MEMORY;
      PRAGMA cache_size=-262144;
      PRAGMA locking_mode=EXCLUSIVE;
      CREATE TABLE stops(stopId TEXT PRIMARY KEY NOT NULL,stopCode TEXT NOT NULL,stopName TEXT NOT NULL,lat REAL NOT NULL,lon REAL NOT NULL,isTrainStation INTEGER NOT NULL);
      CREATE TABLE routes(routeId TEXT PRIMARY KEY NOT NULL,lineNumber TEXT NOT NULL,operatorName TEXT NOT NULL,routeType TEXT NOT NULL,routeDesc TEXT NOT NULL);
      CREATE TABLE trips(tripId TEXT PRIMARY KEY NOT NULL,routeId TEXT NOT NULL,serviceId TEXT NOT NULL,tripBaseId TEXT NOT NULL,shapeId TEXT);
      CREATE TABLE stop_times(id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,routeId TEXT NOT NULL,tripId TEXT NOT NULL,stopId TEXT NOT NULL,stopSequence INTEGER NOT NULL,departureMinutesFromMidnight INTEGER NOT NULL,arrivalMinutesFromMidnight INTEGER NOT NULL);
      CREATE TABLE calendar(serviceId TEXT NOT NULL,startDate TEXT NOT NULL,endDate TEXT NOT NULL,monday INTEGER NOT NULL,tuesday INTEGER NOT NULL,wednesday INTEGER NOT NULL,thursday INTEGER NOT NULL,friday INTEGER NOT NULL,saturday INTEGER NOT NULL,sunday INTEGER NOT NULL);
      CREATE TABLE trip_id_to_date(routeKey TEXT NOT NULL,tripBaseId TEXT NOT NULL,fromDate TEXT NOT NULL,toDate TEXT NOT NULL,dayInWeek INTEGER NOT NULL);
      CREATE TABLE shapes(shapeId TEXT NOT NULL,shapePtLat REAL NOT NULL,shapePtLon REAL NOT NULL,shapePtSequence INTEGER NOT NULL);
    """)

    stop_map = {}
    batch = []
    next_id = 1
    for row in sorted(stops, key=lambda r: value(r, "stop_id")):
        source_id = value(row, "stop_id")
        try:
            lat, lon = float(value(row, "stop_lat")), float(value(row, "stop_lon"))
        except ValueError:
            continue
        if not source_id or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        stop_id = str(next_id)
        next_id += 1
        stop_map[source_id] = stop_id
        batch.append((stop_id, value(row, "stop_code", default=source_id),
                      value(row, "stop_name", default=source_id), lat, lon, 0))
        if len(batch) >= BATCH:
            insert_batch(cur, "INSERT INTO stops VALUES(?,?,?,?,?,?)", batch)
    insert_batch(cur, "INSERT INTO stops VALUES(?,?,?,?,?,?)", batch)

    agencies = {value(r, "agency_id"): value(r, "agency_name", default="Transit operator")
                for r in rows(GTFS_ZIP, "agency.txt")}
    route_modes = {"0": "LIGHT_RAIL", "1": "SUBWAY", "2": "TRAIN", "3": "BUS", "715": "BUS"}
    batch = []
    for row in routes:
        rid = value(row, "route_id")
        if not rid:
            continue
        batch.append((rid, value(row, "route_short_name", default=value(row, "route_long_name", default=rid)),
                      agencies.get(value(row, "agency_id"), "Transit operator"),
                      route_modes.get(value(row, "route_type"), "OTHER"), rid))
    insert_batch(cur, "INSERT OR REPLACE INTO routes VALUES(?,?,?,?,?)", batch)

    trip_map = {}
    batch = []
    for row in trips:
        tid, rid = value(row, "trip_id"), value(row, "route_id")
        if not tid or not rid:
            continue
        sid, shape = value(row, "service_id"), value(row, "shape_id")
        trip_map[tid] = (rid, sid, shape)
        batch.append((tid, rid, sid, tid, shape))
        if len(batch) >= BATCH:
            insert_batch(cur, "INSERT OR REPLACE INTO trips VALUES(?,?,?,?,?)", batch)
    insert_batch(cur, "INSERT OR REPLACE INTO trips VALUES(?,?,?,?,?)", batch)

    exceptions_by_service = defaultdict(dict)
    for row in exceptions:
        sid = value(row, "service_id")
        date_text = iso_date(value(row, "date"))
        kind = value(row, "exception_type")
        if sid and date_text and kind in ("1", "2"):
            exceptions_by_service[sid][date_text] = int(kind)

    calendar_batch = []
    for row in calendars:
        sid = value(row, "service_id")
        start_text, end_text = iso_date(value(row, "start_date")), iso_date(value(row, "end_date"))
        if not sid or not start_text or not end_text:
            continue
        start, end = dt.date.fromisoformat(start_text), dt.date.fromisoformat(end_text)
        flags = [value(row, day) == "1" for day in
                 ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")]
        service_exceptions = exceptions_by_service.get(sid, {})
        day = start
        while day <= end:
            date_text = day.isoformat()
            exception = service_exceptions.get(date_text)
            active = (exception == 1) if exception is not None else flags[day.weekday()]
            if active:
                weekday_flags = [int(i == day.weekday()) for i in range(7)]
                calendar_batch.append((sid, date_text, date_text, *weekday_flags))
                if len(calendar_batch) >= BATCH:
                    insert_batch(cur, "INSERT INTO calendar VALUES(?,?,?,?,?,?,?,?,?,?)", calendar_batch)
            day += dt.timedelta(days=1)
        for date_text, exception in service_exceptions.items():
            extra = dt.date.fromisoformat(date_text)
            if exception == 1 and (extra < start or extra > end):
                weekday_flags = [int(i == extra.weekday()) for i in range(7)]
                calendar_batch.append((sid, date_text, date_text, *weekday_flags))
                if len(calendar_batch) >= BATCH:
                    insert_batch(cur, "INSERT INTO calendar VALUES(?,?,?,?,?,?,?,?,?,?)", calendar_batch)
    insert_batch(cur, "INSERT INTO calendar VALUES(?,?,?,?,?,?,?,?,?,?)", calendar_batch)

    # Stream the 13M+ stop_times rows; batch writes instead of one SQLite execute per row.
    first_stop = {}
    batch = []
    invalid_times = missing_stops = 0
    stop_sql = ("INSERT INTO stop_times(routeId,tripId,stopId,stopSequence,"
                "departureMinutesFromMidnight,arrivalMinutesFromMidnight) VALUES(?,?,?,?,?,?)")
    for row in iter_rows(GTFS_ZIP, "stop_times.txt"):
        tid, source_stop = value(row, "trip_id"), value(row, "stop_id")
        trip, stop_id = trip_map.get(tid), stop_map.get(source_stop)
        if trip is None:
            continue
        if stop_id is None:
            missing_stops += 1
            continue
        seq = int(value(row, "stop_sequence", default="0") or 0)
        dep, arr = minutes(value(row, "departure_time")), minutes(value(row, "arrival_time"))
        if dep < 0 and arr < 0:
            invalid_times += 1
            continue
        if dep < 0:
            dep = arr
        if arr < 0:
            arr = dep
        batch.append((trip[0], tid, stop_id, seq, dep, arr))
        old = first_stop.get(tid)
        if old is None or seq < old[0]:
            first_stop[tid] = (seq, dep)
        if len(batch) >= BATCH:
            insert_batch(cur, stop_sql, batch)
    insert_batch(cur, stop_sql, batch)

    first_departures = defaultdict(list)
    for tid, (_, dep) in first_stop.items():
        first_departures[(trip_map[tid][0], dep)].append(tid)

    shape_batch = []
    shape_count = 0
    for row in iter_rows(GTFS_ZIP, "shapes.txt"):
        try:
            sid = value(row, "shape_id")
            lat, lon = float(value(row, "shape_pt_lat")), float(value(row, "shape_pt_lon"))
            seq = int(value(row, "shape_pt_sequence"))
        except ValueError:
            continue
        if not sid or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        shape_batch.append((sid, lat, lon, seq))
        shape_count += 1
        if len(shape_batch) >= BATCH:
            insert_batch(cur, "INSERT INTO shapes VALUES(?,?,?,?)", shape_batch)
    insert_batch(cur, "INSERT INTO shapes VALUES(?,?,?,?)", shape_batch)

    trip_date_batch = []
    mapped = 0
    for row in iter_rows(TRIP_ZIP):
        rid = value(row, "LineDetailRecordId")
        dep = minutes(value(row, "DepartureTime"))
        start, end = iso_date(value(row, "FromDate", "fromDate")), iso_date(value(row, "ToDate", "Todate"))
        try:
            dow = int(value(row, "DayInWeek"))
        except ValueError:
            continue
        if not rid or dep < 0 or not start or not end or not 1 <= dow <= 7:
            continue
        for tid in first_departures.get((rid, dep), ()):
            trip_date_batch.append((rid, tid, start, end, dow))
            mapped += 1
            if len(trip_date_batch) >= BATCH:
                insert_batch(cur, "INSERT INTO trip_id_to_date VALUES(?,?,?,?,?)", trip_date_batch)
    insert_batch(cur, "INSERT INTO trip_id_to_date VALUES(?,?,?,?,?)", trip_date_batch)

    cur.execute("""UPDATE stops SET isTrainStation=1 WHERE stopId IN
      (SELECT DISTINCT st.stopId FROM stop_times st JOIN trips t ON t.tripId=st.tripId
       JOIN routes r ON r.routeId=t.routeId WHERE r.routeType IN ('TRAIN','LIGHT_RAIL','SUBWAY'))""")

    cur.executescript("""
      CREATE INDEX idx_stop_times_stop ON stop_times(stopId);
      CREATE INDEX idx_stop_times_trip ON stop_times(tripId,stopSequence);
      CREATE INDEX idx_stop_times_departure ON stop_times(stopId,departureMinutesFromMidnight);
      CREATE INDEX idx_trips_route ON trips(routeId);
      CREATE INDEX idx_calendar_service_date ON calendar(serviceId,startDate,endDate);
      CREATE INDEX idx_shapes_id_seq ON shapes(shapeId,shapePtSequence);
      CREATE INDEX idx_trip_date_match ON trip_id_to_date(routeKey,tripBaseId,fromDate,toDate,dayInWeek);
      CREATE INDEX idx_stops_code ON stops(stopCode);
      CREATE INDEX idx_stops_name ON stops(stopName);
    """)
    con.commit()
    cur.execute("ANALYZE")
    con.commit()

    counts = {table: cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
              for table in ("stops", "routes", "trips", "calendar", "stop_times", "trip_id_to_date", "shapes")}
    if min(counts[key] for key in ("stops", "routes", "trips", "stop_times", "shapes")) <= 0:
        raise SystemExit(f"Core data validation failed: {counts}")
    orphans = cur.execute("""SELECT COUNT(*) FROM stop_times st
      LEFT JOIN trips t ON t.tripId=st.tripId WHERE t.tripId IS NULL""").fetchone()[0]
    if orphans:
        raise SystemExit(f"Found {orphans} orphan stop_times rows")
    check = cur.execute("PRAGMA quick_check(1)").fetchone()[0]
    if check != "ok":
        raise SystemExit(f"SQLite quick_check failed: {check}")
    con.close()

    print("Database built and validated:", counts)
    print("TripIdToDate exact matches:", mapped)
    print("Invalid stop times skipped:", invalid_times, "missing stops:", missing_stops)
    print("Shape points:", shape_count, "database bytes:", os.path.getsize(OUT))


if __name__ == "__main__":
    main()
