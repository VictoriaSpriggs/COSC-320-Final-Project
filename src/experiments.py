"""Reproducible routing, resilience, and sensitivity analyses on the GTFS graph."""
from __future__ import annotations
import json
import math
from pathlib import Path
import pandas as pd
from src.transport_graph import Graph, component_count

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


def load_graph():
    vdf = pd.read_csv(DATA / "vertices.csv").fillna("")
    edf = pd.read_csv(DATA / "edges.csv").fillna("")
    graph = Graph(vdf["stop_id"].tolist(), edf.to_dict("records"))
    return vdf, edf, graph


def reachable_ordered_pairs(vertices, edges):
    """Return all reachable directed ordered pairs (u,v), u != v."""
    adj = {v: [] for v in vertices}
    for e in edges:
        adj[e["from_stop_id"]].append(e["to_stop_id"])
    pairs = set()
    for source in vertices:
        seen, stack = {source}, [source]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        pairs.update((source, target) for target in seen if target != source)
    return pairs


def run():
    vdf, edf, g = load_graph()
    vertices = g.vertices
    if len(vertices) < 2:
        raise ValueError("At least two vertices are required for analysis.")
    names = dict(zip(vdf.stop_id, vdf.stop_name))
    def canonical_name(value):
        return str(value).strip().lower().replace(" (metro)", "").replace("northbound", "").replace("southbound", "").removesuffix(" sb").removesuffix(" nb").removesuffix(" eb").removesuffix(" wb").strip()
    modes_by_stop = dict(zip(vdf["stop_id"], vdf["mode"]))
    bridges, cuts = g.bridges_and_articulations()
    bridge_set = {tuple(sorted(x)) for x in bridges}

    # One reproducible reachable OD pair per mode. The origin has the largest
    # outgoing service-record degree; the destination maximizes shortest time.
    od_pairs, od_selection = [], []
    for mode in sorted(vdf["mode"].unique()):
        mode_vertices = set(vdf.loc[vdf["mode"] == mode, "stop_id"])
        degree = {}
        for e in g.edge_records:
            if e["from_stop_id"] in mode_vertices and e["to_stop_id"] in mode_vertices:
                degree[e["from_stop_id"]] = degree.get(e["from_stop_id"], 0) + 1
        if not degree:
            continue
        origin = sorted(degree, key=lambda x: (-degree[x], x))[0]
        distances = g.dijkstra(origin)
        reachable = [(cost, stop) for stop, cost in distances.items()
                     if stop in mode_vertices and stop != origin and math.isfinite(cost)
                     and canonical_name(names.get(stop, stop)) != canonical_name(names.get(origin, origin))]
        if not reachable:
            continue
        farthest = max(cost for cost, _ in reachable)
        destination = sorted(stop for cost, stop in reachable if cost == farthest)[0]
        od_pairs.append((origin, destination))
        od_selection.append({
            "mode": mode, "origin": origin, "origin_name": names.get(origin, ""),
            "destination": destination, "destination_name": names.get(destination, ""),
            "selection_rule": "highest outgoing service-record degree origin; farthest finite shortest-time destination with a distinct normalized stop name"
        })

    routing = []
    for (s, t), selection in zip(od_pairs, od_selection):
        cost, path = g.dijkstra(s, t)
        # Independent path-sum verification using raw edge rows, not the Dijkstra
        # parent/distance dictionaries.
        edge_min = {}
        for e in g.edge_records:
            key = (e["from_stop_id"], e["to_stop_id"])
            edge_min[key] = min(edge_min.get(key, math.inf), float(e["travel_time_min"]))
        recomputed = sum(edge_min[(u, v)] for u, v in zip(path, path[1:])) if path else None
        routing.append({
            **selection, "cost_min": None if math.isinf(cost) else cost,
            "independently_recomputed_cost_min": recomputed, "path": path,
            "path_stop_names": [names.get(x, x) for x in path],
            "intermediate_stop_names": [names.get(x, x) for x in path[1:-1]]
        })

    # One-factor-at-a-time travel-time uncertainty: all scheduled segment
    # weights multiplied by a common factor; no other parameter changes.
    weight_scenarios = {}
    for label, multiplier in [("baseline", 1.0), ("scheduled_plus_10_percent", 1.1),
                              ("scheduled_plus_25_percent", 1.25)]:
        values = []
        for s, t in od_pairs:
            c, _ = g.dijkstra(s, t, weight_multiplier=multiplier)
            values.append(None if math.isinf(c) else c)
        weight_scenarios[label] = values

    # Expanded-state constrained shortest path; route_id changes count as
    # transfers. This models within-feed route changes, not intermodal transfers.
    constrained_routing, transfer_wait_scenarios = [], []
    for (s, t), selection in zip(od_pairs, od_selection):
        for k in (0, 1, 2):
            c, path, used = g.constrained_dijkstra(s, t, k, transfer_penalty_min=0.0)
            constrained_routing.append({
                "mode": selection["mode"], "origin": s, "destination": t,
                "maximum_transfers": k,
                "total_cost_min_including_assumed_wait": None if math.isinf(c) else c,
                "path": path, "transfers_used": used if path else None
            })
        for wait_penalty in (0.0, 5.0, 10.0):
            c, path, used = g.constrained_dijkstra(s, t, 2, transfer_penalty_min=wait_penalty)
            transfer_wait_scenarios.append({
                "mode": selection["mode"], "origin": s, "destination": t,
                "assumed_wait_penalty_per_transfer_min": wait_penalty,
                "maximum_transfers": 2,
                "total_cost_min_including_assumed_wait": None if math.isinf(c) else c,
                "path": path, "transfers_used": used if path else None
            })

    physical_links = sorted({tuple(sorted((e["from_stop_id"], e["to_stop_id"])))
                             for e in g.edge_records}, key=str)
    directed_pairs = {(e["from_stop_id"], e["to_stop_id"]) for e in g.edge_records}
    bidirectional = [p for p in physical_links if (p[0], p[1]) in directed_pairs
                     and (p[1], p[0]) in directed_pairs]
    critical_links = [p for p in physical_links if p in bridge_set]
    noncritical_links = [p for p in physical_links if p not in bridge_set]
    base_pairs = reachable_ordered_pairs(vertices, g.edge_records)
    base_adj = g.simple_undirected_projection()
    base_components = component_count(vertices, base_adj)

    def weak_component_sizes(vertex_subset, adjacency):
        allowed, seen, sizes = set(vertex_subset), set(), []
        for root in sorted(allowed):
            if root in seen:
                continue
            seen.add(root)
            stack, size = [root], 0
            while stack:
                u = stack.pop(); size += 1
                for v in adjacency.get(u, ()):
                    if v in allowed and v not in seen:
                        seen.add(v); stack.append(v)
            sizes.append(size)
        return sorted(sizes, reverse=True)

    component_sizes = weak_component_sizes(vertices, base_adj)
    per_mode_components = {}
    for mode in sorted(vdf["mode"].unique()):
        mode_vertices = vdf.loc[vdf["mode"] == mode, "stop_id"].tolist()
        mode_set = set(mode_vertices)
        mode_edges = [e for e in g.edge_records
                      if e["from_stop_id"] in mode_set and e["to_stop_id"] in mode_set]
        mg = Graph(mode_vertices, mode_edges)
        per_mode_components[mode] = weak_component_sizes(mode_vertices, mg.simple_undirected_projection())

    interventions = []
    def evaluate_intervention(name, changed_edges, description):
        changed_graph = Graph(vertices, changed_edges)
        after_pairs = reachable_ordered_pairs(vertices, changed_edges)
        after_components = component_count(vertices, changed_graph.simple_undirected_projection())
        route_effects = []
        for s, t in od_pairs:
            before, _ = g.dijkstra(s, t)
            after, _ = changed_graph.dijkstra(s, t)
            route_effects.append({
                "origin": s, "destination": t,
                "baseline_min": None if math.isinf(before) else before,
                "modified_min": None if math.isinf(after) else after,
                "change_min": None if math.isinf(before) or math.isinf(after) else after - before,
                "newly_unreachable": math.isfinite(before) and math.isinf(after)
            })
        interventions.append({
            "name": name, "description": description,
            "weak_components_before": base_components,
            "weak_components_after": after_components,
            "directed_reachable_ordered_pairs_before": len(base_pairs),
            "directed_reachable_ordered_pairs_after": len(after_pairs),
            "newly_unreachable_ordered_pairs": len(base_pairs - after_pairs),
            "newly_unreachable_pair_examples": sorted(list(base_pairs - after_pairs))[:25],
            "selected_od_travel_time_effects": route_effects
        })

    if not critical_links or not noncritical_links:
        raise ValueError("Need at least one real bridge and one real non-bridge for the five intervention design.")
    if bidirectional:
        # Removing only one observed direction is a meaningful directed
        # intervention because the reverse physical direction remains.
        u, v = bidirectional[0]
        direction = (u, v)
        changed = [dict(e) for e in g.edge_records
                   if not (e["from_stop_id"] == direction[0] and e["to_stop_id"] == direction[1])]
        evaluate_intervention("direction_specific_arc_closure", changed,
                              f"Remove direction {direction[0]} -> {direction[1]} while preserving the observed reverse direction {direction[1]} -> {direction[0]}.")
    else:
        u, v = physical_links[0]
        direction = next(((a, b) for a, b in ((u, v), (v, u))
                          if (a, b) in directed_pairs), (u, v))
        changed = [dict(e) for e in g.edge_records
                   if not (e["from_stop_id"] == direction[0] and e["to_stop_id"] == direction[1])]
        evaluate_intervention("direction_specific_arc_closure_no_reverse_observed", changed,
                              f"Remove observed direction {direction}; no reverse-direction arc exists in the snapshot, so this equals a physical-link closure in this dataset.")

    u, v = critical_links[0]
    changed = [dict(e) for e in g.edge_records if {e["from_stop_id"], e["to_stop_id"]} != {u, v}]
    evaluate_intervention("critical_bridge_physical_closure", changed,
                          f"Remove bridge endpoint pair {u} -- {v}, including all service records and directions.")

    u, v = noncritical_links[0]
    changed = [dict(e) for e in g.edge_records if {e["from_stop_id"], e["to_stop_id"]} != {u, v}]
    evaluate_intervention("noncritical_nonbridge_physical_closure", changed,
                          f"Remove non-bridge endpoint pair {u} -- {v}; the weak-component count should not increase.")

    # A second physical closure from a different mode if available, otherwise
    # the last bridge. This demonstrates that structural effects vary by area.
    first_mode = modes_by_stop.get(critical_links[0][0])
    second_bridge = next((p for p in critical_links[1:]
                          if modes_by_stop.get(p[0]) != first_mode),
                         critical_links[-1])
    u, v = second_bridge
    changed = [dict(e) for e in g.edge_records if {e["from_stop_id"], e["to_stop_id"]} != {u, v}]
    evaluate_intervention("second_bridge_physical_closure", changed,
                          f"Remove a second real bridge endpoint pair {u} -- {v}.")

    # Choose an edge actually used by a selected OD path, so the weight-change
    # experiment is tied to a meaningful routing question.
    route_choice = next((r for r in routing if len(r["path"]) > 1), None)
    if route_choice is None:
        raise ValueError("No selected OD route available for weight intervention.")
    u, v = route_choice["path"][0], route_choice["path"][1]
    changed = [dict(e) for e in g.edge_records]
    for e in changed:
        if e["from_stop_id"] == u and e["to_stop_id"] == v:
            e["travel_time_min"] = float(e["travel_time_min"]) * 1.5
    evaluate_intervention("selected_route_edge_weight_increase_50_percent", changed,
                          f"Increase every parallel service weight on selected OD path edge {u} -> {v} by 50%; this is an assumed disruption, not an observed delay.")

    # Three magnitudes on the same real selected-route edge, measuring the
    # complete selected OD route rather than only the isolated edge itself.
    weight_disruptions = []
    s, t = route_choice["origin"], route_choice["destination"]
    for factor in (1.25, 1.5, 2.0):
        changed = [dict(e) for e in g.edge_records]
        for e in changed:
            if e["from_stop_id"] == u and e["to_stop_id"] == v:
                e["travel_time_min"] = float(e["travel_time_min"]) * factor
        gg = Graph(vertices, changed)
        before, _ = g.dijkstra(s, t)
        after, after_path = gg.dijkstra(s, t)
        weight_disruptions.append({
            "edge": [u, v], "origin": s, "destination": t,
            "multiplier": factor, "baseline_route_cost_min": before,
            "modified_route_cost_min": after,
            "change_min": after - before if math.isfinite(after) else None,
            "modified_path": after_path
        })

    # Small student-constructed synthetic graph for explaining cut vertices.
    synthetic_vertices = ["S0", "S1", "S2", "S3"]
    synthetic_edges = [
        {"from_stop_id":"S0","to_stop_id":"S1","travel_time_min":1,"mode":"SYNTHETIC"},
        {"from_stop_id":"S1","to_stop_id":"S0","travel_time_min":1,"mode":"SYNTHETIC"},
        {"from_stop_id":"S1","to_stop_id":"S2","travel_time_min":1,"mode":"SYNTHETIC"},
        {"from_stop_id":"S2","to_stop_id":"S1","travel_time_min":1,"mode":"SYNTHETIC"},
        {"from_stop_id":"S1","to_stop_id":"S3","travel_time_min":1,"mode":"SYNTHETIC"},
        {"from_stop_id":"S3","to_stop_id":"S1","travel_time_min":1,"mode":"SYNTHETIC"}
    ]
    sg = Graph(synthetic_vertices, synthetic_edges)
    synthetic_bridges, synthetic_cuts = sg.bridges_and_articulations()

    report = {
        "vertex_count": len(vertices), "directed_arc_record_count": len(edf),
        "physical_connection_count": len(physical_links),
        "unique_directed_endpoint_pair_count": len(directed_pairs),
        "weak_component_count": base_components,
        "weak_component_sizes_descending": component_sizes,
        "weak_component_sizes_by_mode": per_mode_components,
        "directed_reachable_ordered_pair_count": len(base_pairs),
        "bridge_count": len(bridges), "bridges": bridges,
        "articulation_point_count": len(cuts), "articulation_points": cuts,
        "routing_investigations": routing, "routing_pair_selection": od_selection,
        "constrained_routing_investigations": constrained_routing,
        "transfer_wait_sensitivity_scenarios": transfer_wait_scenarios,
        "weight_scenarios": weight_scenarios,
        "five_interventions": interventions,
        "three_disruption_magnitudes": weight_disruptions,
        "clearly_labeled_synthetic_cut_demonstration": {
            "is_real_transit_data": False,
            "purpose": "A separate synthetic example showing how bridge and articulation-point detection works.",
            "vertices": synthetic_vertices, "edges": synthetic_edges,
            "bridges": synthetic_bridges, "articulation_points": synthetic_cuts,
            "closure_example": "Removing S0-S1 isolates S0; removing S1 separates S0, S2, and S3."
        },
        "notes": [
            "OD pairs are deterministic coverage examples, not claims about passenger demand or importance.",
            "Directed reachability counts ordered pairs (u,v), u != v, in the directed graph.",
            "Global weight multipliers and edge disruptions are assumptions, not observed delays.",
            "Transfer waits of 0, 5, and 10 minutes are assumed; the selected route may use fewer than two transfers.",
            "A physical connection is one unordered endpoint pair, regardless of service records or direction.",
            "No cross-feed/intermodal transfer edges are inferred because feed-specific stop IDs are not proven to identify the same physical platform or transfer path."
        ]
    }
    (DATA / "analysis_results.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    run()
