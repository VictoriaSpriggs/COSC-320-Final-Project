"""Graph algorithms for the COSC 320 transportation project.

No graph-library algorithms are used. All graded graph procedures are implemented
directly in this module.
"""
from __future__ import annotations
from collections import defaultdict, deque
import heapq
import math

class Graph:
    def __init__(self, vertices, edges):
        self.vertices = list(vertices)
        self.adj = {v: [] for v in self.vertices}
        self.edge_records = []
        for e in edges:
            u, v = e["from_stop_id"], e["to_stop_id"]
            w = float(e["travel_time_min"])
            if u not in self.adj or v not in self.adj:
                continue
            if not math.isfinite(w) or w < 0:
                raise ValueError("Dijkstra requires finite nonnegative weights")
            self.adj[u].append((v, w, e))
            self.edge_records.append(e)
        for u in self.adj:
            self.adj[u].sort(key=lambda x: (str(x[0]), x[1]))

    def bfs(self, start):
        if start not in self.adj:
            raise KeyError(start)
        seen, order = {start}, []
        q = deque([start])
        while q:
            u = q.popleft()
            order.append(u)
            for v, _, _ in self.adj[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return order

    def dfs(self, start):
        if start not in self.adj:
            raise KeyError(start)
        seen, order, stack = set(), [], [start]
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            order.append(u)
            # Reverse so traversal order is deterministic and ascending.
            for v, _, _ in reversed(self.adj[u]):
                if v not in seen:
                    stack.append(v)
        return order

    def dijkstra(self, start, goal=None, banned_vertices=None, banned_arcs=None,
                 weight_multiplier=1.0):
        if start not in self.adj:
            raise KeyError(start)
        banned_vertices = set(banned_vertices or ())
        banned_arcs = set(banned_arcs or ())
        if start in banned_vertices:
            return (math.inf, []) if goal is not None else {}
        dist = {v: math.inf for v in self.vertices}
        parent = {}
        dist[start] = 0.0
        pq = [(0.0, str(start), start)]
        settled = set()
        while pq:
            d, _, u = heapq.heappop(pq)
            if u in settled or d != dist[u]:
                continue
            settled.add(u)
            if goal is not None and u == goal:
                break
            for v, w, rec in self.adj[u]:
                if v in banned_vertices or (u, v) in banned_arcs:
                    continue
                nd = d + w * weight_multiplier
                if nd < dist[v]:
                    dist[v] = nd
                    parent[v] = u
                    heapq.heappush(pq, (nd, str(v), v))
        if goal is None:
            return dist
        if goal not in self.adj or math.isinf(dist[goal]):
            return math.inf, []
        path, cur = [], goal
        while cur != start:
            path.append(cur)
            cur = parent[cur]
        path.append(start)
        path.reverse()
        return dist[goal], path

    def simple_undirected_projection(self):
        """Collapse directions, modes, and parallel services to endpoint pairs."""
        adj = {v: set() for v in self.vertices}
        for e in self.edge_records:
            u, v = e["from_stop_id"], e["to_stop_id"]
            if u != v:
                adj[u].add(v)
                adj[v].add(u)
        return adj

    def bridges_and_articulations(self):
        """Tarjan low-link algorithm on the simple undirected projection."""
        adj = self.simple_undirected_projection()
        timer = 0
        tin, low = {}, {}
        bridges, cuts = set(), set()

        def dfs(u, parent):
            nonlocal timer
            tin[u] = low[u] = timer
            timer += 1
            children = 0
            for v in sorted(adj[u], key=str):
                if v == parent:
                    continue
                if v in tin:
                    low[u] = min(low[u], tin[v])
                else:
                    dfs(v, u)
                    low[u] = min(low[u], low[v])
                    if low[v] > tin[u]:
                        bridges.add(tuple(sorted((u, v), key=str)))
                    if parent is not None and low[v] >= tin[u]:
                        cuts.add(u)
                    children += 1
            if parent is None and children > 1:
                cuts.add(u)

        for v in self.vertices:
            if v not in tin:
                dfs(v, None)
        return sorted(bridges, key=str), sorted(cuts, key=str)

    def constrained_dijkstra(self, start, goal, max_transfers, transfer_penalty_min=0.0):
        """Shortest scheduled-time route with at most max_transfers route changes.

        A transfer is counted when the route_id changes between consecutive
        edge records. Route-specific parallel edges are retained in the graph.
        The expanded state is (stop_id, last_route_id, transfers_used).
        Waiting time is not included in the edge weights.
        """
        if max_transfers < 0:
            raise ValueError("max_transfers must be nonnegative")
        if not math.isfinite(float(transfer_penalty_min)) or transfer_penalty_min < 0:
            raise ValueError("transfer_penalty_min must be finite and nonnegative")
        if start not in self.adj or goal not in self.adj:
            raise KeyError("Unknown origin or destination")
        initial = (start, None, 0)
        dist = {initial: 0.0}
        parent = {}
        pq = [(0.0, 0, str(start), "", initial)]
        best_state = None
        while pq:
            cost, _, _, _, state = heapq.heappop(pq)
            if cost != dist[state]:
                continue
            u, last_route, transfers = state
            if u == goal:
                best_state = state
                break
            for v, w, rec in self.adj[u]:
                route = rec.get("route_id") or rec.get("route_ids") or rec.get("mode", "UNKNOWN")
                # Aggregated legacy route_ids may contain multiple route IDs;
                # use the route_id field generated by the current builder.
                route = str(route).split("|")[0]
                transfer_added = 1 if last_route is not None and route != last_route else 0
                new_transfers = transfers + transfer_added
                if new_transfers > max_transfers:
                    continue
                nxt = (v, route, new_transfers)
                nc = cost + w + transfer_added * float(transfer_penalty_min)
                if nc < dist.get(nxt, math.inf):
                    dist[nxt] = nc
                    parent[nxt] = state
                    heapq.heappush(pq, (nc, new_transfers, str(v), route, nxt))
        if best_state is None:
            return math.inf, [], 0
        states, cur = [], best_state
        while cur != initial:
            states.append(cur)
            cur = parent[cur]
        states.append(initial)
        states.reverse()
        return dist[best_state], [s[0] for s in states], best_state[2]


def exhaustive_shortest_cost(vertices, edges, start, goal):
    """Independent exhaustive simple-path oracle for tiny validation graphs.

    Nonnegative weights ensure a shortest walk has a simple-path representative.
    This deliberately exponential oracle is used only for seeded graphs of at
    most eight vertices, not for the real transit network.
    """
    adjacency = {v: [] for v in vertices}
    for e in edges:
        adjacency[e["from_stop_id"]].append(
            (e["to_stop_id"], float(e["travel_time_min"])))
    best = math.inf
    def visit(u, visited, cost):
        nonlocal best
        if cost >= best:
            return
        if u == goal:
            best = cost
            return
        for v, w in adjacency[u]:
            if v not in visited:
                visit(v, visited | {v}, cost + w)
    visit(start, {start}, 0.0)
    return best


def component_count(vertices, undirected_adj, removed_vertices=None, removed_edge=None):
    removed_vertices = set(removed_vertices or ())
    seen, count = set(), 0
    for root in vertices:
        if root in removed_vertices or root in seen:
            continue
        count += 1
        stack = [root]
        seen.add(root)
        while stack:
            u = stack.pop()
            for v in undirected_adj.get(u, ()):
                if v in removed_vertices or (removed_edge and
                    tuple(sorted((u, v), key=str)) == tuple(sorted(removed_edge, key=str))):
                    continue
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
    return count
