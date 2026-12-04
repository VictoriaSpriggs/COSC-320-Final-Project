"""Download and derive a Baltimore MTA GTFS stop-to-stop graph.

A directed edge is derived only from consecutive stop_time records in an actual
scheduled trip active on the selected service date. Its weight is the median of
observed scheduled segment durations for that directed stop pair and mode.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, statistics, urllib.request, zipfile
from collections import defaultdict
from datetime import datetime, date, timezone
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
FEEDS = {
    "LOCAL_BUS": "https://feeds.mta.maryland.gov/gtfs/local-bus",
    "LIGHT_RAIL": "https://feeds.mta.maryland.gov/gtfs/light-rail",
    "METRO": "https://feeds.mta.maryland.gov/gtfs/metro",
    "MARC": "https://feeds.mta.maryland.gov/gtfs/marc",
}
# Baltimore City-centered bounding rectangle; explicitly a study-area filter,
# not a claim that the rectangle is an official MTA boundary.
BBOX = {"min_lat": 39.27, "max_lat": 39.33, "min_lon": -76.66, "max_lon": -76.57}

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def download_feeds():
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {"retrieved_at_utc": datetime.now(timezone.utc).isoformat(), "feeds": {}}
    for mode, url in FEEDS.items():
        path = RAW / f"{mode.lower()}.zip"
        req = urllib.request.Request(url, headers={"User-Agent": "COSC320-Student-Project/1.0"})
        with urllib.request.urlopen(req, timeout=90) as response, open(path, "wb") as out:
            out.write(response.read())
        manifest["feeds"][mode] = {"url": url, "file": str(path.relative_to(ROOT)),
                                   "sha256": sha256(path), "bytes": path.stat().st_size}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest

def read_gtfs_table(zf, filename):
    try:
        with zf.open(filename) as f:
            return pd.read_csv(f, dtype=str).fillna("")
    except KeyError:
        return pd.DataFrame()

def gtfs_seconds(value):
    if not value:
        return None
    parts = value.split(":")
    if len(parts) != 3:
        return None
    try:
        h, m, s = map(int, parts)
        return h * 3600 + m * 60 + s
    except ValueError:
        return None

def active_service_ids(calendar, calendar_dates, service_day):
    day_col = service_day.strftime("%A").lower()
    ymd = service_day.strftime("%Y%m%d")
    active = set()
    if not calendar.empty:
        for _, row in calendar.iterrows():
            if row.get("start_date", "") <= ymd <= row.get("end_date", "") and row.get(day_col) == "1":
                active.add(row["service_id"])
    if not calendar_dates.empty:
        for _, row in calendar_dates.iterrows():
            if row.get("date") == ymd:
                if row.get("exception_type") == "1":
                    active.add(row["service_id"])
                elif row.get("exception_type") == "2":
                    active.discard(row["service_id"])
    return active

def derive(service_date):
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    if not all((RAW / f"{m.lower()}.zip").exists() for m in FEEDS):
        raise FileNotFoundError("GTFS ZIPs missing. Run with --download first.")
    vertex_map, observations, provenance = {}, defaultdict(list), []
    source_hashes = {}
    feed_stats = {}
    for mode, url in FEEDS.items():
        path = RAW / f"{mode.lower()}.zip"
        source_hashes[mode] = {"url": url, "sha256": sha256(path)}
        with zipfile.ZipFile(path) as zf:
            stops = read_gtfs_table(zf, "stops.txt")
            trips = read_gtfs_table(zf, "trips.txt")
            times = read_gtfs_table(zf, "stop_times.txt")
            routes = read_gtfs_table(zf, "routes.txt")
            calendar = read_gtfs_table(zf, "calendar.txt")
            exceptions = read_gtfs_table(zf, "calendar_dates.txt")
            if any(x.empty for x in (stops, trips, times)):
                raise ValueError(f"{mode}: required GTFS table missing or empty")
            stops["stop_lat"] = pd.to_numeric(stops["stop_lat"], errors="coerce")
            stops["stop_lon"] = pd.to_numeric(stops["stop_lon"], errors="coerce")
            stops = stops.dropna(subset=["stop_lat", "stop_lon"])
            stops = stops[(stops.stop_lat.between(BBOX["min_lat"], BBOX["max_lat"])) &
                          (stops.stop_lon.between(BBOX["min_lon"], BBOX["max_lon"]))]
            keep = set(stops.stop_id)
            for _, s in stops.iterrows():
                sid = f"{mode}:{s.stop_id}"
                vertex_map[sid] = {
                    "stop_id": sid, "source_stop_id": s.stop_id,
                    "stop_name": s.get("stop_name", ""),
                    "location_type": s.get("location_type", "0") or "0",
                    "vertex_type": ("station" if s.get("location_type", "0") == "1" else "stop"),
                    "stop_lat": float(s.stop_lat), "stop_lon": float(s.stop_lon),
                    "mode": mode, "source_feed": url
                }
            active = active_service_ids(calendar, exceptions, service_date)
            if not active:
                raise ValueError(f"{mode}: no active services found for {service_date}; check feed calendar")
            trips = trips[trips.service_id.isin(active)]
            trips = trips[trips.route_id.isin(set(routes.route_id))] if not routes.empty else trips
            feed_stats[mode] = {
                "stops_inside_study_bbox": int(len(stops)),
                "active_service_ids": int(len(active)),
                "active_trips": int(len(trips)),
                "active_route_ids": int(trips.route_id.nunique()),
                "source_stop_time_rows_for_active_trips": None
            }
            trip_mode = dict(zip(trips.trip_id, trips.route_id))
            # Keep the complete active-trip sequence before applying the study
            # boundary. Filtering first would falsely connect two in-area stops
            # separated by an out-of-area stop.
            times = times[times.trip_id.isin(set(trip_mode))].copy()
            feed_stats[mode]["source_stop_time_rows_for_active_trips"] = int(len(times))
            times["seq"] = pd.to_numeric(times.stop_sequence, errors="coerce")
            times = times.dropna(subset=["seq"])
            times["arr_s"] = times.arrival_time.map(gtfs_seconds)
            times["dep_s"] = times.departure_time.map(gtfs_seconds)
            times["event_s"] = times.apply(
                lambda r: r.dep_s if pd.notna(r.dep_s) else r.arr_s, axis=1)
            times = times.dropna(subset=["event_s"])
            for trip_id, group in times.sort_values(["trip_id", "seq"]).groupby("trip_id"):
                rows = list(group.to_dict("records"))
                for a, b in zip(rows, rows[1:]):
                    # Only truly consecutive GTFS stops that both lie inside
                    # the declared study area can create an edge.
                    if a["stop_id"] not in keep or b["stop_id"] not in keep:
                        continue
                    if a["stop_id"] == b["stop_id"]:
                        continue
                    # Arrival at next stop minus departure at previous stop.
                    t0 = a["dep_s"] if pd.notna(a["dep_s"]) else a["arr_s"]
                    t1 = b["arr_s"] if pd.notna(b["arr_s"]) else b["dep_s"]
                    if pd.isna(t0) or pd.isna(t1):
                        continue
                    seconds = t1 - t0
                    # GTFS times may exceed 24:00; negative values indicate invalid
                    # or inconsistent source records and are excluded, not repaired.
                    if seconds <= 0:
                        continue
                    u, v = f"{mode}:{a['stop_id']}", f"{mode}:{b['stop_id']}"
                    observations[(u, v, mode, trip_mode[trip_id])].append({
                        "minutes": seconds / 60.0, "trip_id": trip_id,
                        "route_id": trip_mode[trip_id], "service_date": service_date.isoformat(),
                        "source_url": url, "source_file": "stop_times.txt"
                    })
    manifest = {
        "project_imported_at_utc": datetime.now(timezone.utc).isoformat(),
        "student_upload_date": "2026-12-03 (conversation date; exact original feed download date is not encoded in the ZIP files)",
        "source_download_timestamp": "Unknown; the uploaded GTFS ZIPs do not establish when they were originally downloaded.",
        "feeds": {}
    }
    for mode, url in FEEDS.items():
        path = RAW / f"{mode.lower()}.zip"
        manifest["feeds"][mode] = {
            "url": url,
            "file": str(path.relative_to(ROOT)),
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
            "acquisition_method": "GTFS ZIP uploaded by the student; copied unchanged into data/raw"
        }
    (OUT / "source_manifest.json").write_text(json.dumps(manifest, indent=2))

    edges = []
    for (u, v, mode, route_id), obs in sorted(observations.items()):
        durations = [x["minutes"] for x in obs]
        med = statistics.median(durations)
        trip_ids = sorted({x["trip_id"] for x in obs})
        edges.append({
            "from_stop_id": u, "to_stop_id": v, "mode": mode,
            "route_id": route_id, "travel_time_min": round(med, 6),
            "observed_trip_count": len(obs),
            "route_ids": route_id, "trip_ids": "|".join(trip_ids),
            "weight_method": "median scheduled arrival-at-next minus departure-at-previous",
            "service_date": service_date.isoformat(),
            "source_url": FEEDS[mode], "source_file": "stop_times.txt"
        })
    # Keep only vertices participating in at least one derived edge; no fabricated links.
    used = {e["from_stop_id"] for e in edges} | {e["to_stop_id"] for e in edges}
    vertices = [v for k, v in sorted(vertex_map.items()) if k in used]
    vertex_df = pd.DataFrame(vertices)
    edge_df = pd.DataFrame(edges)
    vertex_df.to_csv(OUT / "vertices.csv", index=False)
    edge_df.to_csv(OUT / "edges.csv", index=False)

    # Derived representations are generated from the canonical vertex/edge CSVs.
    vertex_ids = [x["stop_id"] for x in vertices]
    adjacency = {sid: [] for sid in vertex_ids}
    matrix = pd.DataFrame(float("inf"), index=vertex_ids, columns=vertex_ids)
    for e in edges:
        adjacency[e["from_stop_id"]].append({
            "to": e["to_stop_id"], "mode": e["mode"],
            "travel_time_min": e["travel_time_min"]
        })
        current = matrix.loc[e["from_stop_id"], e["to_stop_id"]]
        matrix.loc[e["from_stop_id"], e["to_stop_id"]] = min(float(current), e["travel_time_min"])
    for sid in adjacency:
        adjacency[sid].sort(key=lambda x: (x["to"], x["mode"]))
    (OUT / "adjacency_list.json").write_text(json.dumps(adjacency, indent=2))
    matrix = matrix.replace(float("inf"), "INF")
    matrix.to_csv(OUT / "adjacency_matrix_min_minutes.csv")
    unique_directed_pairs = {(e["from_stop_id"], e["to_stop_id"]) for e in edges}
    physical = {tuple(sorted((e["from_stop_id"], e["to_stop_id"]))) for e in edges}
    summary = {
        "study_area_bbox": BBOX, "service_date": service_date.isoformat(),
        "vertex_count": len(vertices), "directed_arc_record_count": len(edges),
        "physical_connection_count": len(physical),
        "unique_directed_endpoint_pairs": len(unique_directed_pairs),
        "directed_simple_density": (len(unique_directed_pairs) / (len(vertices) * (len(vertices)-1))
                                    if len(vertices) > 1 else 0.0),
        "adjacency_matrix_semantics": "minimum scheduled time among parallel mode/service records; INF means no observed directed arc",
        "adjacency_matrix_cells": len(vertices) * len(vertices),
        "adjacency_list_entry_count": len(edges),
        "weight_quality_by_mode": {mode: {
            "edge_record_count": int(len(group)),
            "minimum_scheduled_segment_min": float(group["travel_time_min"].min()),
            "median_scheduled_segment_min": float(group["travel_time_min"].median()),
            "maximum_scheduled_segment_min": float(group["travel_time_min"].max()),
            "edge_records_under_0_5_min": int((group["travel_time_min"] < 0.5).sum()),
            "edge_records_under_1_min": int((group["travel_time_min"] < 1.0).sum())
        } for mode, group in edge_df.groupby("mode")},
        "adjacency_matrix_storage_complexity": "O(|V|^2) cells",
        "adjacency_list_storage_complexity": "O(|V|+|A|)",
        "modes": sorted({v["mode"] for v in vertices}),
        "meets_30_vertices": len(vertices) >= 30,
        "meets_50_physical_connections": len(physical) >= 50,
        "meets_two_modes": len({v["mode"] for v in vertices}) >= 2,
        "source_feeds": source_hashes,
        "feed_filter_statistics": feed_stats,
        "limitations": [
            "Scheduled in-vehicle segment times are not door-to-door journey times.",
            "Waiting and transfer penalties are not included in edge weights.",
            "Only consecutive stops in trips active on the selected service date are used; edge records are kept separate by route_id so transfer-constrained routing can track route changes.",
            "Stops outside the stated bounding rectangle are excluded.",
            "Original GTFS download timestamps are not embedded in the supplied ZIPs; the student upload date is recorded separately and is not represented as the feed retrieval date.",
            "Separate feed stop IDs are not assumed to be the same physical stop; no cross-feed transfer edges are inferred.",
            "A physical connection is conservatively counted once per unordered endpoint pair across modes and route services."
        ]
    }
    (OUT / "build_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    if not (summary["meets_30_vertices"] and summary["meets_50_physical_connections"] and summary["meets_two_modes"]):
        print("\nWARNING: Real source data do not meet all assignment minima for this scope/date.")
        print("Do not fabricate links. Adjust study boundary or service date with instructor approval.")
    return summary

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--download", action="store_true")
    p.add_argument("--date", default=date.today().isoformat(), help="GTFS service date YYYY-MM-DD")
    args = p.parse_args()
    if args.download:
        download_feeds()
    derive(date.fromisoformat(args.date))

if __name__ == "__main__":
    main()
