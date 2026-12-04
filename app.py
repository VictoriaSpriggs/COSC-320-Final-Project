"""Interactive Streamlit interface for the derived MTA graph."""
import math
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from src.transport_graph import Graph

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
st.set_page_config(page_title="Baltimore Transit Network", layout="wide")
st.title("Baltimore Public Transit Network Analysis")
st.caption("COSC 320 · Graph Theory · MTA GTFS-derived network")

if not (DATA / "vertices.csv").exists() or not (DATA / "edges.csv").exists():
    st.error("Dataset not built yet. Run: python -m src.build_dataset --download")
    st.stop()

vdf = pd.read_csv(DATA / "vertices.csv").fillna("")
edf = pd.read_csv(DATA / "edges.csv").fillna("")
summary_path = DATA / "build_summary.json"
summary = __import__("json").loads(summary_path.read_text()) if summary_path.exists() else {}
st.info("Weights are scheduled in-vehicle segment times. Waiting, walking, and transfer penalties are not included.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Stops", len(vdf))
c2.metric("Directed edge records", len(edf))
c3.metric("Physical endpoint pairs", len({tuple(sorted(x)) for x in zip(edf.from_stop_id, edf.to_stop_id)}))
c4.metric("Modes", len(set(vdf["mode"])))

vertices = vdf.stop_id.tolist()
edges = edf.to_dict("records")
g = Graph(vertices, edges)
names = dict(zip(vdf.stop_id, vdf.stop_name))
labels = {sid: f"{names.get(sid, sid)} [{sid}]" for sid in vertices}

tab1, tab2, tab3, tab4 = st.tabs(["Route planner", "Graph exploration", "Resilience", "Data provenance"])

with tab1:
    left, right = st.columns(2)
    with left:
        origin = st.selectbox("Origin", vertices, format_func=lambda x: labels[x], key="origin")
        destination = st.selectbox("Destination", vertices, index=min(1, len(vertices)-1),
                                   format_func=lambda x: labels[x], key="destination")
        max_transfers = st.number_input("Maximum transfers", min_value=0, max_value=10, value=1)
        transfer_wait = st.number_input("Assumed wait penalty per transfer (minutes)",
                                        min_value=0.0, max_value=60.0, value=0.0, step=1.0)
    if st.button("Calculate routes"):
        cost, path = g.dijkstra(origin, destination)
        if path:
            st.success(f"Shortest scheduled in-vehicle time: {cost:.2f} minutes")
            st.write(" → ".join(labels[x] for x in path))
            st.write("Intermediate stops:", [names.get(x, x) for x in path[1:-1]])
            segment_rows = []
            for u, v in zip(path, path[1:]):
                candidates = [rec for nxt, weight, rec in g.adj[u] if nxt == v]
                best = min(candidates, key=lambda rec: float(rec["travel_time_min"]))
                segment_rows.append({
                    "from": names.get(u, u), "to": names.get(v, v),
                    "mode": best.get("mode", ""),
                    "route_id": best.get("route_id", ""),
                    "scheduled_segment_min": float(best["travel_time_min"])
                })
            st.dataframe(pd.DataFrame(segment_rows), use_container_width=True)
        else:
            st.warning("No directed route exists between these stops in this graph.")
        cc, cp, ct = g.constrained_dijkstra(
            origin, destination, int(max_transfers), transfer_penalty_min=float(transfer_wait))
        if cp:
            st.write(f"Constrained route (≤ {max_transfers} transfers; includes assumed wait penalty): {cc:.2f} minutes")
            st.write(" → ".join(labels[x] for x in cp))
            st.write(f"Route changes (transfers) used: {ct}")
        else:
            st.warning("No route satisfies the selected transfer limit.")
with tab2:
    selected = st.selectbox("Traversal start", vertices, format_func=lambda x: labels[x])
    if st.button("Run BFS"):
        st.write([names.get(x, x) for x in g.bfs(selected)])
    if st.button("Run DFS"):
        st.write([names.get(x, x) for x in g.dfs(selected)])
    st.subheader("Stop locations")
    fig = go.Figure()
    coords = {r.stop_id: (r.stop_lat, r.stop_lon, r.stop_name) for r in vdf.itertuples()}
    for mode, group_edges in edf.groupby("mode"):
        lat_line, lon_line, hover_line = [], [], []
        for e in group_edges.itertuples():
            if e.from_stop_id not in coords or e.to_stop_id not in coords:
                continue
            a, b = coords[e.from_stop_id], coords[e.to_stop_id]
            lat_line.extend([a[0], b[0], None])
            lon_line.extend([a[1], b[1], None])
            hover_line.extend([f"{a[2]} → {b[2]}: {e.travel_time_min:.2f} min", "", ""])
        fig.add_trace(go.Scattermapbox(
            lat=lat_line, lon=lon_line, mode="lines",
            line={"width": 2}, name=f"{mode} scheduled connections",
            text=hover_line, hoverinfo="text"))
    for mode, group in vdf.groupby("mode"):
        fig.add_trace(go.Scattermapbox(
            lat=group.stop_lat, lon=group.stop_lon, mode="markers",
            marker={"size": 9}, name=f"{mode} stops",
            text=[f"{r.stop_name}<br>{r.stop_id}" for r in group.itertuples()],
            hoverinfo="text"))
    fig.update_layout(mapbox={"style": "open-street-map", "zoom": 10,
                              "center": {"lat": 39.30, "lon": -76.62}},
                      margin={"l": 0, "r": 0, "t": 0, "b": 0}, height=550)
    st.plotly_chart(fig, use_container_width=True)
with tab3:
    bridges, cuts = g.bridges_and_articulations()
    st.write(f"Bridges in simple undirected projection: {len(bridges)}")
    st.write(bridges)
    st.write(f"Articulation points: {len(cuts)}")
    st.write(cuts)
    st.caption("These are structural results on the undirected projection, not guarantees about directed or mode-specific service.")
    edge_index = st.selectbox("Select an edge record to edit", list(range(len(edges))))
    chosen = edges[edge_index]
    st.write(f"{labels.get(chosen['from_stop_id'], chosen['from_stop_id'])} → "
             f"{labels.get(chosen['to_stop_id'], chosen['to_stop_id'])} · "
             f"{chosen['mode']} · {chosen['travel_time_min']} minutes")
    edit_weight = st.number_input("New scheduled segment weight (minutes)",
                                  min_value=0.0, value=float(chosen["travel_time_min"]),
                                  step=0.5, key=f"edited_weight_{edge_index}")
    remove_kind = st.radio("Removal operation",
                           ["Keep graph", "Remove selected directed record",
                            "Remove physical endpoint pair (all directions/modes)",
                            "Remove a vertex"], horizontal=False)
    remove_vertex = st.selectbox("Vertex to remove", vertices,
                                 format_func=lambda x: labels[x], key="remove_vertex")
    altered_vertices = list(vertices)
    altered = [dict(e) for e in edges]
    if remove_kind == "Remove selected directed record":
        altered.pop(edge_index)
    elif remove_kind == "Remove physical endpoint pair (all directions/modes)":
        a, b = chosen["from_stop_id"], chosen["to_stop_id"]
        altered = [e for e in altered if {e["from_stop_id"], e["to_stop_id"]} != {a, b}]
    elif remove_kind == "Remove a vertex":
        altered_vertices.remove(remove_vertex)
        altered = [e for e in altered if e["from_stop_id"] != remove_vertex and e["to_stop_id"] != remove_vertex]
    if remove_kind == "Keep graph":
        # Apply the user's weight edit to every record for the selected directed
        # endpoint pair and mode, leaving all other records unchanged.
        for e in altered:
            if (e["from_stop_id"] == chosen["from_stop_id"] and
                e["to_stop_id"] == chosen["to_stop_id"] and e["mode"] == chosen["mode"] and
                e.get("route_id", "") == chosen.get("route_id", "")):
                e["travel_time_min"] = edit_weight
    altered_graph = Graph(altered_vertices, altered)
    from src.transport_graph import component_count
    st.write("Weak components after the selected modification:",
             component_count(altered_vertices, altered_graph.simple_undirected_projection()))
    mod_cost, mod_path = altered_graph.dijkstra(origin, destination) if origin in altered_vertices and destination in altered_vertices else (math.inf, [])
    if mod_path:
        st.write(f"Recomputed route: {mod_cost:.2f} minutes")
        st.write(" → ".join(labels.get(x, x) for x in mod_path))
    else:
        st.warning("No directed route remains for the selected origin and destination.")
    st.caption("The physical-link option removes all direction and mode/service records for that endpoint pair. The directed-record option removes only the selected row. Weight edits apply only to the selected mode, route ID, and directed endpoint pair.")
with tab4:
    st.json(summary)
    st.dataframe(vdf, use_container_width=True)
    st.dataframe(edf, use_container_width=True)
    st.write("Official feeds: https://www.mta.maryland.gov/developer-resources")
