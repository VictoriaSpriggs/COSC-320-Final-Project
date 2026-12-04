import math, random, pytest
from src.transport_graph import Graph, exhaustive_shortest_cost, component_count

def E(u, v, w, mode="BUS"):
    return {"from_stop_id":u, "to_stop_id":v, "travel_time_min":w, "mode":mode}

def test_eight_hand_checked_edge_cases():
    # 1: isolated vertex
    g = Graph(["a", "b"], [])
    assert g.bfs("a") == ["a"]
    assert g.dijkstra("a", "b")[0] == math.inf
    # 2: single edge
    g = Graph(["a","b"], [E("a","b",3)])
    assert g.dijkstra("a","b") == (3.0, ["a","b"])
    # 3: disconnected components
    g = Graph(["a","b","c","d"], [E("a","b",1), E("c","d",1)])
    assert g.dijkstra("a","d")[1] == []
    # 4: zero-weight edge
    g = Graph(["a","b","c"], [E("a","b",0), E("b","c",2)])
    assert g.dijkstra("a","c")[0] == 2
    # 5: competing routes
    g = Graph(["a","b","c","d"], [E("a","b",1),E("b","d",8),E("a","c",2),E("c","d",2)])
    assert g.dijkstra("a","d")[0] == 4
    # 6: parallel service records collapse to one physical endpoint pair
    g = Graph(["a","b"], [E("a","b",2,"BUS"), E("a","b",3,"RAIL")])
    assert g.bridges_and_articulations()[0] == [("a","b")]
    # 7: articulation point
    g = Graph(["a","b","c"], [E("a","b",1),E("b","a",1),E("b","c",1)])
    assert "b" in g.bridges_and_articulations()[1]
    # 8: invalid negative weight
    with pytest.raises(ValueError):
        Graph(["a","b"], [E("a","b",-1)])

def test_bfs_dfs_visit_reachable_vertices_once():
    g = Graph(["a","b","c","d"], [E("a","b",1),E("a","c",1),E("b","d",1),E("c","d",1)])
    assert set(g.bfs("a")) == {"a","b","c","d"}
    assert len(g.dfs("a")) == 4

def test_dijkstra_ties_are_deterministic():
    # Equal-cost alternatives resolve by sorted vertex/adjacency order.
    edges = [E("a", "c", 1), E("c", "d", 1), E("a", "b", 1), E("b", "d", 1)]
    g = Graph(["a", "b", "c", "d"], edges)
    assert g.dijkstra("a", "d") == (2.0, ["a", "b", "d"])

def test_dijkstra_matches_independent_bellman_ford_oracle_on_25_seeded_graphs():
    rng = random.Random(3202026)
    for case in range(25):
        n = rng.randint(2, 8)
        vertices = [str(i) for i in range(n)]
        edges = []
        for u in vertices:
            for v in vertices:
                if u != v and rng.random() < 0.24:
                    edges.append(E(u, v, rng.randint(0, 15)))
        g = Graph(vertices, edges)
        for s in vertices:
            for t in vertices:
                got, _ = g.dijkstra(s, t)
                expected = exhaustive_shortest_cost(vertices, edges, s, t)
                assert got == expected, (case, s, t, got, expected)

def test_bridge_and_articulation_against_deletion_component_recount():
    rng = random.Random(3202027)
    for case in range(25):
        n = rng.randint(2, 8)
        vertices = [str(i) for i in range(n)]
        edges = []
        for i in range(n):
            for j in range(i+1, n):
                if rng.random() < 0.3:
                    edges.extend([E(str(i),str(j),1), E(str(j),str(i),1)])
        g = Graph(vertices, edges)
        adj = g.simple_undirected_projection()
        base = component_count(vertices, adj)
        bridges, cuts = g.bridges_and_articulations()
        expected_bridges = set()
        for u in vertices:
            for v in adj[u]:
                pair = tuple(sorted((u,v)))
                if pair in expected_bridges:
                    continue
                if component_count(vertices, adj, removed_edge=pair) > base:
                    expected_bridges.add(pair)
        expected_cuts = {v for v in vertices
                         if component_count(vertices, adj, removed_vertices={v}) > base}
        assert set(bridges) == expected_bridges
        assert set(cuts) == expected_cuts

def test_constrained_route_transfer_limit():
    g = Graph(["a","b","c"], [E("a","b",2,"BUS"), E("b","c",2,"RAIL")])
    assert g.constrained_dijkstra("a","c",0)[1] == []
    cost, path, transfers = g.constrained_dijkstra("a","c",1)
    assert (cost, path, transfers) == (4.0, ["a","b","c"], 1)

def test_metamorphic_adding_edge_does_not_worsen_shortest_path():
    rng = random.Random(3202028)
    for _ in range(25):
        vs = ["a","b","c","d"]
        es = [E("a","b",rng.randint(1,9)), E("b","d",rng.randint(1,9))]
        before = Graph(vs, es).dijkstra("a","d")[0]
        es2 = es + [E("a","d",rng.randint(1,12))]
        after = Graph(vs, es2).dijkstra("a","d")[0]
        assert after <= before

def test_metamorphic_weight_increase_cannot_improve_shortest_path():
    rng = random.Random(3202029)
    for _ in range(25):
        w1, w2, direct = rng.randint(1, 8), rng.randint(1, 8), rng.randint(1, 20)
        original = [E("a", "b", w1), E("b", "c", w2), E("a", "c", direct)]
        changed = [E("a", "b", w1 + rng.randint(1, 10)), *original[1:]]
        before = Graph(["a", "b", "c"], original).dijkstra("a", "c")[0]
        after = Graph(["a", "b", "c"], changed).dijkstra("a", "c")[0]
        assert after >= before

def test_metamorphic_vertex_relabeling_preserves_cost():
    rng = random.Random(3202030)
    for _ in range(25):
        w1, w2 = rng.randint(0, 10), rng.randint(0, 10)
        original = [E("a", "b", w1), E("b", "c", w2)]
        relabeled = [E("x", "y", w1), E("y", "z", w2)]
        assert Graph(["a", "b", "c"], original).dijkstra("a", "c")[0] == \
               Graph(["x", "y", "z"], relabeled).dijkstra("x", "z")[0]


def test_constrained_route_counts_route_changes_not_only_mode_changes():
    edges = [
        {"from_stop_id":"a","to_stop_id":"b","travel_time_min":2,
         "mode":"BUS","route_id":"10"},
        {"from_stop_id":"b","to_stop_id":"c","travel_time_min":2,
         "mode":"BUS","route_id":"20"},
    ]
    g = Graph(["a","b","c"], edges)
    assert g.constrained_dijkstra("a","c",0)[1] == []
    cost, path, transfers = g.constrained_dijkstra("a","c",1)
    assert (cost, path, transfers) == (4.0, ["a","b","c"], 1)


def test_constrained_route_adds_assumed_transfer_wait_penalty():
    edges = [
        {"from_stop_id":"a","to_stop_id":"b","travel_time_min":2,
         "mode":"BUS","route_id":"10"},
        {"from_stop_id":"b","to_stop_id":"c","travel_time_min":2,
         "mode":"BUS","route_id":"20"},
    ]
    g = Graph(["a","b","c"], edges)
    cost0, _, n0 = g.constrained_dijkstra("a","c",1,transfer_penalty_min=0)
    cost5, _, n5 = g.constrained_dijkstra("a","c",1,transfer_penalty_min=5)
    assert (cost0, n0) == (4.0, 1)
    assert (cost5, n5) == (9.0, 1)
