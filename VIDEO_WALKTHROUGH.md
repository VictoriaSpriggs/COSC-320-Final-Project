# Individual video walkthrough outline (maximum 20 minutes)

The assignment requires an actual narrated MP4 showing the source code and running application. The student must record their own voice and demonstrate their own understanding; this outline is not a substitute for the recording.

1. **Project/data overview — about 2 minutes**
   - Show the folder structure and `README.md`.
   - Open `source_manifest.json`, `build_summary.json`, `vertices.csv`, and `edges.csv`.
   - Explain the study boundary, service date, how GTFS consecutive stop rows become directed edges, why route records are retained, and why there are no inferred cross-feed transfers.
2. **Algorithm walkthrough — about 8 minutes**
   - In `src/transport_graph.py`, explain BFS queue/visited logic.
   - Explain iterative DFS and deterministic neighbor ordering.
   - Explain heap-based Dijkstra, stale entries, nonnegative weights, and the loop invariant.
   - Explain the simple undirected projection and low-link bridge/articulation conditions.
   - Explain expanded-state constrained Dijkstra and how route changes count as transfers.
3. **Working app — about 6 minutes**
   - Launch with `streamlit run app.py`.
   - Select an origin/destination and show route, time, and intermediate stops.
   - Show BFS and DFS.
   - Edit one edge weight and show the recomputed route.
   - Remove a directed edge or vertex and show recomputed reachability/route.
   - Show the bridge/articulation panel and the map.
4. **Validation and findings — about 4 minutes**
   - Run `python -m pytest -q` and show the passing output.
   - Explain the independent shortest-path oracle and deletion-based cut checks.
   - Summarize one resilience finding and one data limitation.

Keep the total recording under 20 minutes. Include the MP4 in the final Canvas ZIP. Do not submit a silent screen capture or a script in place of the recording.
