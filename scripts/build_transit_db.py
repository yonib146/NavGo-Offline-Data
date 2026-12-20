#!/usr/bin/env python3
"""Build Nav&Go's SQLite transit database from Israel MOT's production GTFS feeds."""
import csv, datetime as dt, io, os, sqlite3, sys, zipfile
from collections import defaultdict

GTFS_ZIP = os.environ.get("GTFS_ZIP", "source/israel-public-transportation.zip")
TRIP_ZIP = os.environ.get("TRIP_ZIP", "source/TripIdToDate.zip")
OUT = os.environ.get("DB_OUT", "offline_transit_db.db")

def rows_from_zip(path, wanted):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        name = next((n for n in names if n.rsplit("/",1)[-1].lower() == wanted.lower()), None)
        if not name: return []
        raw = z.read(name)
    text = raw.decode("utf-8-sig", errors="replace")
    sample = text[:8192]
    try: dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error: dialect = csv.excel
    return list(csv.DictReader(io.StringIO(text), dialect=dialect))

def val(row, *keys, default=""):
    lookup = {str(k).strip().lower(): v for k,v in row.items() if k is not None}
    for k in keys:
        v = lookup.get(k.lower())
        if v is not None and str(v).strip() != "": return str(v).strip()
    return default

def mins(s):
    if not s: return 0
    p = s.strip().split(":")
    if len(p) < 2: return 0
    return int(p[0])*60 + int(p[1])

def date_iso(s):
    s = (s or "").strip()
    if not s: return ""
    for fmt in ("%Y%m%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%d"):
        try: return dt.datetime.strptime(s[:19], fmt).date().isoformat()
        except ValueError: pass
    return ""

def main():
    if os.path.exists(OUT): os.remove(OUT)
    stops = rows_from_zip(GTFS_ZIP, "stops.txt")
    routes = rows_from_zip(GTFS_ZIP, "routes.txt")
    trips = rows_from_zip(GTFS_ZIP, "trips.txt")
    times = rows_from_zip(GTFS_ZIP, "stop_times.txt")
    calendars = rows_from_zip(GTFS_ZIP, "calendar.txt")
    exceptions = rows_from_zip(GTFS_ZIP, "calendar_dates.txt")
    shapes = rows_from_zip(GTFS_ZIP, "shapes.txt")
    if not all((stops, routes, trips, times)):
        raise SystemExit("GTFS is missing one or more required files: stops/routes/trips/stop_times")

    con = sqlite3.connect(OUT)
    cur = con.cursor()
    cur.executescript("""
    PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY;
    CREATE TABLE stops(stopId TEXT PRIMARY KEY NOT NULL,stopCode TEXT NOT NULL,stopName TEXT NOT NULL,lat REAL NOT NULL,lon REAL NOT NULL,isTrainStation INTEGER NOT NULL);
    CREATE TABLE routes(routeId TEXT PRIMARY KEY NOT NULL,lineNumber TEXT NOT NULL,operatorName TEXT NOT NULL,routeType TEXT NOT NULL,routeDesc TEXT NOT NULL);
    CREATE TABLE trips(tripId TEXT PRIMARY KEY NOT NULL,routeId TEXT NOT NULL,serviceId TEXT NOT NULL,tripBaseId TEXT NOT NULL,shapeId TEXT);
    CREATE TABLE stop_times(id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,routeId TEXT NOT NULL,tripId TEXT NOT NULL,stopId TEXT NOT NULL,stopSequence INTEGER NOT NULL,departureMinutesFromMidnight INTEGER NOT NULL,arrivalMinutesFromMidnight INTEGER NOT NULL);
    CREATE TABLE calendar(serviceId TEXT NOT NULL,startDate TEXT NOT NULL,endDate TEXT NOT NULL,monday INTEGER,tuesday INTEGER,wednesday INTEGER,thursday INTEGER,friday INTEGER,saturday INTEGER,sunday INTEGER);
    CREATE TABLE trip_id_to_date(routeKey TEXT NOT NULL,tripBaseId TEXT NOT NULL,fromDate TEXT NOT NULL,toDate TEXT NOT NULL,dayInWeek INTEGER NOT NULL);
    CREATE TABLE shapes(shapeId TEXT NOT NULL,shapePtLat REAL NOT NULL,shapePtLon REAL NOT NULL,shapePtSequence INTEGER NOT NULL);
    """)
    # The app currently parses stopId as an integer; use stable numeric surrogates while preserving MOT stop_code.
    stop_map = {}
    for i,r in enumerate(sorted(stops,key=lambda x:val(x,"stop_id")),1):
        sid=val(r,"stop_id")
        if not sid: continue
        stop_map[sid]=str(i)
        try: lat=float(val(r,"stop_lat")); lon=float(val(r,"stop_lon"))
        except ValueError: continue
        cur.execute("INSERT INTO stops VALUES(?,?,?,?,?,0)",(str(i),val(r,"stop_code",default=sid),val(r,"stop_name",default=sid),lat,lon))
    agency_names={val(r,"agency_id"):val(r,"agency_name",default="Transit operator") for r in rows_from_zip(GTFS_ZIP,"agency.txt")}
    route_modes={"0":"LIGHT_RAIL","1":"SUBWAY","2":"TRAIN","3":"BUS","715":"BUS"}
    route_type={}
    for r in routes:
        rid=val(r,"route_id")
        if not rid: continue
        aid=val(r,"agency_id")
        typ=route_modes.get(val(r,"route_type"),"OTHER")
        route_type[rid]=typ
        cur.execute("INSERT OR REPLACE INTO routes VALUES(?,?,?,?,?)",(rid,val(r,"route_short_name",default=val(r,"route_long_name",default=rid)),agency_names.get(aid,"Transit operator"),typ,rid))
    trip_rows={}
    for r in trips:
        tid=val(r,"trip_id"); rid=val(r,"route_id")
        if not tid or not rid: continue
        sid=val(r,"service_id")
        shape=val(r,"shape_id")
        trip_rows[tid]=(rid,sid,shape)
        cur.execute("INSERT OR REPLACE INTO trips VALUES(?,?,?,?,?)",(tid,rid,sid,tid,shape))
    # Use GTFS's service calendar, expanding weekly rules to individual dates so calendar_dates exceptions are honored.
    active=defaultdict(set)
    for r in calendars:
        service=val(r,"service_id"); start=date_iso(val(r,"start_date")); end=date_iso(val(r,"end_date"))
        if not service or not start or not end: continue
        d=dt.date.fromisoformat(start); last=dt.date.fromisoformat(end)
        flags=[val(r,k)=="1" for k in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")]
        while d<=last:
            if flags[d.weekday()]: active[service].add(d.isoformat())
            d+=dt.timedelta(days=1)
    for r in exceptions:
        service=val(r,"service_id"); day=date_iso(val(r,"date")); typ=val(r,"exception_type")
        if service and day:
            if typ=="1": active[service].add(day)
            elif typ=="2": active[service].discard(day)
    for service, days in active.items():
        for day in sorted(days):
            weekday=dt.date.fromisoformat(day).weekday()
            flags=[int(i==weekday) for i in range(7)]
            cur.execute("INSERT INTO calendar VALUES(?,?,?,?,?,?,?,?,?,?)",(service,day,day,*flags))
    # Stop times, with routeId denormalized for compatibility with app-side queries.
    first_departures=defaultdict(list)
    for r in times:
        tid=val(r,"trip_id"); sid=val(r,"stop_id")
        if tid not in trip_rows or sid not in stop_map: continue
        rid=trip_rows[tid][0]
        seq=int(val(r,"stop_sequence",default="0") or 0)
        dep=mins(val(r,"departure_time")); arr=mins(val(r,"arrival_time",default=val(r,"departure_time")))
        cur.execute("INSERT INTO stop_times(routeId,tripId,stopId,stopSequence,departureMinutesFromMidnight,arrivalMinutesFromMidnight) VALUES(?,?,?,?,?,?)",(rid,tid,stop_map[sid],seq,dep,arr))
        if seq == min_seq_by_trip.get(tid, seq) if False else False: pass
    # Determine each trip's first stop departure time for exact TripIdToDate matching.
    cur.execute("SELECT tripId,routeId,departureMinutesFromMidnight FROM stop_times WHERE stopSequence=(SELECT MIN(s2.stopSequence) FROM stop_times s2 WHERE s2.tripId=stop_times.tripId)")
    for tid,rid,dep in cur.fetchall(): first_departures[(rid,dep)].append(tid)
    # Supplemental official operator trip IDs; match only by route_id and scheduled first departure, never fuzzy IDs.
    with zipfile.ZipFile(TRIP_ZIP) as z:
        members=[n for n in z.namelist() if not n.endswith("/")]
        if not members: raise SystemExit("TripIdToDate archive contains no data file")
        raw=z.read(members[0])
    txt=raw.decode("utf-8-sig",errors="replace")
    try: dialect=csv.Sniffer().sniff(txt[:8192],delimiters=",;\t")
    except csv.Error: dialect=csv.excel
    mapped=0
    for r in csv.DictReader(io.StringIO(txt),dialect=dialect):
        rid=val(r,"LineDetailRecordId"); departure=mins(val(r,"DepartureTime"))
        start=date_iso(val(r,"FromDate","fromDate")); end=date_iso(val(r,"ToDate","Todate"))
        try: dow=int(val(r,"DayInWeek"))
        except ValueError: continue
        if not rid or not start or not end or not 1<=dow<=7: continue
        for tid in first_departures.get((rid,departure),[]):
            cur.execute("INSERT INTO trip_id_to_date VALUES(?,?,?,?,?)",(rid,tid,start,end,dow)); mapped+=1
    # Mark stops served by rail/light-rail trips.
    cur.execute("""UPDATE stops SET isTrainStation=1 WHERE stopId IN
      (SELECT DISTINCT st.stopId FROM stop_times st JOIN trips t ON t.tripId=st.tripId
       JOIN routes r ON r.routeId=t.routeId WHERE r.routeType IN ('TRAIN','LIGHT_RAIL','SUBWAY'))""")
    cur.executescript("""
    CREATE INDEX idx_stop_times_stop ON stop_times(stopId);
    CREATE INDEX idx_stop_times_trip ON stop_times(tripId,stopSequence);
    CREATE INDEX idx_trips_route ON trips(routeId);
    CREATE INDEX idx_calendar_service_date ON calendar(serviceId,startDate,endDate);
    CREATE INDEX idx_shapes_id_seq ON shapes(shapeId,shapePtSequence);
    CREATE INDEX idx_trip_date_match ON trip_id_to_date(routeKey,tripBaseId,fromDate,toDate,dayInWeek);
    """)
    for r in shapes:
        try:
            cur.execute("INSERT INTO shapes VALUES(?,?,?,?)",(val(r,"shape_id"),float(val(r,"shape_pt_lat")),float(val(r,"shape_pt_lon")),int(val(r,"shape_pt_sequence"))))
        except (ValueError,TypeError): continue
    con.commit()
    counts={t:cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("stops","routes","trips","stop_times","calendar","trip_id_to_date","shapes")}
    if min(counts[k] for k in ("stops","routes","trips","stop_times")) == 0: raise SystemExit(f"Validation failed: {counts}")
    cur.execute("PRAGMA integrity_check")
    if cur.fetchone()[0] != "ok": raise SystemExit("SQLite integrity_check failed")
    con.close()
    print("Database built and validated:", counts, "TripIdToDate exact matches:", mapped)

if __name__=="__main__": main()
