# Mathematical reasoning notes

## Graph model
Let \(G=(V,E,w)\) be a directed weighted multigraph at the service-record level.
Each vertex is a GTFS stop record identified by `(feed, stop_id)`. Each directed
arc is a consecutive-stop movement observed in at least one scheduled trip on
the selected service date. The weight is the median scheduled segment duration
in minutes for that ordered pair, mode, and route ID. Distinct route IDs remain
separate parallel arc records so the constrained-routing algorithm can count
route changes. For the simple undirected projection, direction, mode, and
service multiplicity are collapsed by unordered endpoint pair.

A missing directed arc means no qualifying consecutive-stop observation was
found in the selected feed/date/boundary; it does not prove that no real-world
connection exists. A zero matrix entry must not be used to mean both “no edge”
and “zero cost”; use infinity or a separate adjacency indicator.

## Dijkstra loop invariant
At the beginning of each main-loop iteration, every settled vertex has its true
minimum distance from the source, and `dist[v]` is the length of the shortest
currently discovered path to each unsettled vertex. The priority queue extracts
an unsettled vertex with minimum tentative distance. Since every edge weight is
nonnegative, any path reaching that vertex later must have cost at least the
extracted distance; therefore settling it is safe. Relaxing outgoing edges
preserves the invariant. Negative weights invalidate this argument.

## Low-link bridge and articulation conditions
In a DFS tree, `tin[u]` is the discovery time and `low[u]` is the smallest
discovery time reachable from the subtree rooted at `u` using tree edges and
at most one back edge. A tree edge `(u,v)` with parent `u` is a bridge exactly
when `low[v] > tin[u]`: the child's subtree has no back edge to `u` or an
ancestor. A non-root vertex `u` is an articulation point if some DFS child `v`
has `low[v] >= tin[u]`; removing `u` separates that child's subtree. A DFS root
is an articulation point exactly when it has more than one DFS-tree child.

The implementation runs this logic on a simple undirected projection. Parallel
arcs and opposite directions are collapsed before DFS so one physical endpoint
pair is not mistaken for multiple independent graph edges.

## Complexity
For \(V\) vertices and \(A\) directed arc records, BFS and DFS are
\(O(|V|+|A|)\). Heap-based Dijkstra is \(O((|V|+|A|)\log |V|)\) for a
binary heap, with standard adjacency-list assumptions. Bridge/articulation
detection is \(O(|V|+|E_p|)\), where \(E_p\) is the number of unique undirected
endpoint pairs in the projection. An adjacency matrix uses \(O(|V|^2)\) space;
adjacency lists use \(O(|V|+|A|)\).

## Expanded-state constrained shortest path
For a maximum of \(k\) route transfers, use states
`(vertex, last_route_id, transfers)`. An edge with route ID `r` increments
the transfer count by one iff a previous route exists and differs from `r`.
Discard transitions whose count exceeds `k`. Dijkstra then runs over this
expanded state graph because each transition cost remains nonnegative. The
state representation is necessary because reaching the same stop with
different previous routes or transfer counts can lead to different future
feasibility. The GTFS feeds in this project do not provide cross-feed transfer
edges, so this computation only considers route changes where the feed's stop
IDs connect; it does not create intermodal transfers between separate feeds.
Scheduled waiting time is not included.

## Required counterexample
An invalid assumption is that Dijkstra works with negative weights. Consider
`s→a` with cost 2, `s→b` with cost 5, and `b→a` with cost -10. Dijkstra may
settle `a` at 2 before discovering the path of cost -5 through `b`. This
demonstrates why nonnegative weights are required. This is a mathematical
counterexample, not a Baltimore transit observation.

## Synthetic worked trace
Use a separate synthetic graph with edges `S→A=4`, `S→B=1`, `B→A=2`,
`A→T=3`, `B→T=9`. Initial distances are `d(S)=0` and all others infinity.
Settle `S`: update `A=4`, `B=1`. Settle `B`: improve `A=3`, set `T=10`.
Settle `A`: improve `T=6`. Settle `T`; the shortest path is `S→B→A→T`
with cost 6. This graph is deliberately synthetic and is not included in the
transportation dataset.
