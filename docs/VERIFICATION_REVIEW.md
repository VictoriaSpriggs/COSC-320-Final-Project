# Algorithm and mathematical verification — review notes


- BFS: queue, mark on enqueue, each reachable vertex processed once. DFS: stack, mark on pop, skip repeats. Both traverse outgoing arcs; O(V+A) time after adjacency construction. DFS stack can contain duplicate pending vertices and use O(A+V) space.
- Dijkstra: finite nonnegative edge weights; minimum tentative distance popped from heap; stale entries skipped. On a shortest path to an unsettled vertex, the first unsettled vertex has a tentative distance no larger than that path's total, so the extracted minimum is final. Strict relaxation maintains predecessor paths. Lazy heap can hold O(A) entries, giving O(V+A log(A+1)) time (plus construction/sorting). The multiplier must also be finite and nonnegative; the current method does not explicitly validate it.
- Low-link: initialize low[u]=tin[u]; minimize with discovery times of nonparent visited neighbors and low values of DFS children. Bridge iff low[child]>tin[parent]; nonroot cut iff low[child]>=tin[parent]; root cut iff more than one DFS child. Applies to simple undirected projection only. DFS core linear, but implementation sorts neighbors and output, adding sorting cost; recursion depth may limit unseen large graphs.
- Constrained Dijkstra: state includes stop, previous route and transfers used; route changes increment count; first boarding does not. Optional nonnegative penalty applies per route change. This is not a time-dependent itinerary or cross-feed transfer model.
- Tests: 11 passed in this review; student screenshot shows 11 passed in 0.12s. Test named Bellman-Ford actually calls exhaustive simple-path oracle; rename for accuracy if editing tests. Eight hand-checked cases, 25 seeded shortest-path graphs, deletion/recount cut checks, three metamorphic properties are present. Passing tests is not a proof of all inputs.


