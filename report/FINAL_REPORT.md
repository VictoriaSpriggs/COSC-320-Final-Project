                                                  COSC 320 — FALL 2026 FINAL PROJECT


           Independent Baltimore Transportation Network
                             Analysis
                                      Graph theory, scheduled transit data, routing, and resilience

                       Student: Victoria Spriggs | Individual project | Submission date: December 3, 2026

                                  GitHub: https://github.com/VictoriaSpriggs/COSC-320-Final-Project

 1. Introduction and study area
 This project constructs a directed weighted graph from four Maryland Department of Transportation Maryland Transit Administration
 (MDOT MTA) General Transit Feed Specification (GTFS) static feeds: Local Bus, Light Rail, Metro Subway, and MARC. The study
 boundary is a Baltimore City-centered rectangle: latitude 39.27–39.33 and longitude −76.66–−76.57. The rectangle is an explicit project
 filter, not an official MTA service boundary. The selected GTFS service date is December 3, 2026.

 A vertex represents a feed-qualified stop record. The unique key combines the feed/mode with the GTFS stop_id, for example
 METRO:7503. This avoids silently merging stop IDs from separate feeds. Each vertex record includes the source stop ID, stop name,
 GTFS location_type, a derived stop/station label, latitude, longitude, and source feed URL. Stops are retained only when they occur in at
 least one qualifying consecutive-stop movement on the selected service date.

 A directed edge is derived only from two consecutive stop_time rows in an actual trip whose service_id is active on the selected date.
 Both endpoints must lie inside the study rectangle. The segment duration is next-stop arrival time minus previous-stop departure time,
 falling back to the available arrival/departure field when one is blank. Nonpositive or malformed durations are excluded. This prevents
 the algorithm from inventing a direct connection between two in-area stops when an out-of-area stop lies between them in the trip
 sequence.

 Dataset size and minimums
  Measure                                       Observed result                              Assignment minimum

  Distinct vertices                             1,087                                        30

  Physical endpoint pairs                       1,296                                        50

  Transportation modes                          4                                            2

  Directed service records                      1,980                                        —


 The dataset exceeds the stated numeric minimums. The four feed subgraphs are not connected to one another: no cross-feed transfer edge is inferred because
 the supplied feeds do not establish that similarly located stops are the same platform or that a safe, usable pedestrian transfer exists. The graph therefore
 represents a union of mode-specific scheduled networks, not a fully integrated multimodal journey planner.

 The project uses scheduled in-vehicle segment times rather than observed vehicle telemetry. Results are not door-to-door travel times
 and should not be interpreted as passenger itineraries.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                                         Page 1
 2. Data provenance and graph formulation
 Source feeds were supplied as ZIP files by the student and copied unchanged into data/raw. The exact original download time was not
 embedded in the ZIPs; the manifest records the student upload date (December 3, 2026) separately and explicitly marks the original
 retrieval timestamp as unknown. SHA-256 hashes identify the exact local snapshots used. The source manifest and edge rows preserve
 the official feed URL, source filename, route_id, trip IDs, service date, and weight derivation method.

  Mode                             Stops                  Edge records                Routes in selected service

  LOCAL_BUS                        1047                   1943                        49

  LIGHT_RAIL                       21                     21                          1

  METRO                            15                     14                          1

  MARC                             4                      2                           1


 Formal model
 Let G=(V,A,w) be a directed weighted multigraph. V is the set of 1,087 feed-qualified GTFS stop records. A contains 1,980 directed
 service records, each identified by its ordered endpoint pair, mode, and route_id. w(a) is the median scheduled segment duration in
 minutes among active trips for that directed endpoint/mode/route combination. Repeated trips are observations used to estimate one
 route-level edge weight; they are not counted as separate physical links.

 A physical connection is an unordered endpoint pair {u,v}; all directions, modes, and route-level services sharing that pair count once.
 The data contain 1,297 unique directed endpoint pairs and 1,296 unordered physical pairs. Parallel service records remain separate in
 the adjacency list and algorithm graph. In the adjacency matrix, the cell M[u,v] stores the minimum scheduled time across parallel
 records for that ordered pair. A missing arc is represented by INF, not zero.

 Density, connectivity, and storage
 Directed simple-graph density is |A_simple|/(|V|(|V|−1)) = 1,297/(1,087×1,086) = 0.001099. The simple undirected projection has 7 weak
 components with sizes 1043, 21, 15, 2, 2, 2, 2. Directed reachability contains 640,446 ordered reachable stop pairs (u,v), u ≠ v.

 The dense matrix representation contains 1,181,569 cells (|V|² = 1,087²) and is 4.76 MB as CSV. The adjacency list has 1,980 service
 entries and is 0.23 MB as JSON. Matrix storage is O(|V|²); adjacency-list storage is O(|V|+|A|). Because density is approximately 0.11%,
 the adjacency list is the more space-efficient representation for traversal and shortest paths.

 The matrix is generated from the same canonical vertices.csv and edges.csv as the adjacency list. It is a minimum-cost simple directed
 view and intentionally loses route identity and parallel-service detail. The adjacency list retains those details for transfer-constrained
 routing.
 Weights are published schedule-derived values, not measured real-time durations. The median reduces sensitivity to individual trip records but does not remove
 schedule interpolation, dwell, traffic, or timetable anomalies. The minimum bus segment is 1 second; 211 bus edge records are under 0.5 minute and 1,052 are
 under 1 minute. Very short published segments are retained and flagged as a data-quality limitation rather than silently corrected.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                                         Page 2
 3. Algorithm implementations and mathematical reasoning
 The graph algorithms are implemented directly in src/transport_graph.py. No graph-library algorithm is used for BFS, DFS, Dijkstra,
 bridges, articulation points, or constrained shortest paths. The graph constructor rejects non-finite and negative edge weights, while
 zero-weight edges are allowed.

 BFS and DFS
 Breadth-first search uses a FIFO queue and a visited set. It visits each reachable vertex once and explores vertices in nondecreasing
 number of edges from the start. Depth-first search uses an explicit stack and visited set. Neighbor lists are sorted, and DFS pushes
 them in reverse order so the resulting traversal is deterministic. Both algorithms handle disconnected graphs by returning only the start
 vertex's reachable component. Their adjacency-list running time is O(|V|+|A|).

 Priority-queue Dijkstra
 Dijkstra uses a binary min-heap of tentative distances. When a vertex u is removed from the heap with its current smallest distance, it is
 settled. The loop invariant is: every settled vertex has its true shortest-path distance from the source; each unsettled dist[v] is the best
 cost of any discovered path to v. Since all weights are nonnegative, any alternative path reaching u later must have cost at least the
 extracted distance, so settling u is safe. Relaxing outgoing edges preserves the invariant. The implementation ignores stale heap entries
 and only replaces a predecessor on a strictly lower cost, making equal-cost tie resolution deterministic under sorted adjacency and heap
 ordering. Complexity is O(|V| + |A| log(1+|A|)) with lazy heap entries; for a simple graph this is commonly written O((|V|+|A|) log |V|).

 Negative weights invalidate the settling argument. Counterexample: s→a has weight 2, s→b has weight 5, and b→a has weight −10.
 Dijkstra can settle a at 2 before discovering the true path s→b→a of cost −5. The implementation therefore raises ValueError for
 negative weights. Zero weights are valid and tested.

 Bridges and articulation points
 Bridge and articulation detection runs on a simple undirected projection: directions, modes, and duplicate service records are collapsed
 into one unordered endpoint pair. In DFS, tin[u] is the discovery time and low[u] is the earliest discovery time reachable from u's subtree
 using tree edges and at most one back edge. For a DFS tree edge (u,v), the edge is a bridge iff low[v] > tin[u]. A non-root u is an
 articulation point if a child v has low[v] ≥ tin[u]. A DFS root is an articulation point iff it has more than one DFS-tree child. The recurrence
 is low[u] = min(tin[u], tin[b] for back-edge neighbors b, low[v] for DFS children v). The strict versus non-strict comparisons distinguish
 whether a subtree can reconnect to the parent itself or an ancestor.

 The projection contains no parallel undirected edges, preventing duplicate bus services or opposite-direction arcs from hiding a true
 bridge or creating a false one. Tarjan low-link detection is O(|V|+|E_p|), where E_p is the unique undirected endpoint set.

 Constrained routing
 The expanded-state algorithm stores (stop, last_route_id, transfers_used). Changing route_id between consecutive edge records adds
 one transfer; the first boarding does not. Transitions exceeding the selected transfer limit are discarded. A nonnegative assumed wait
 penalty may be added at each route change. Dijkstra is run on this expanded state graph. Ordinary Dijkstra on stops alone cannot
 enforce a transfer cap because the best arrival at a stop may have a different previous route or transfer count. This transfer model
 covers route changes within a feed; cross-feed transfers are not represented.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                            Page 3
 4. Validation and verification
 The test suite is in tests/test_algorithms.py. It includes eight hand-checked edge-case graphs: an isolated vertex, a single edge,
 disconnected components, a zero-weight edge, competing routes, parallel services, an articulation point, and a negative-weight rejection
 case. Additional tests verify BFS/DFS reachability, deterministic equal-cost tie handling, route-change transfer counting, and
 transfer-wait penalties.

 Twenty-five seeded random directed graphs (seed 3202026; 2–8 vertices) are tested for all source/destination pairs. Dijkstra costs are
 compared with a separately implemented exhaustive simple-path oracle. Because the test graphs have nonnegative weights, a shortest
 walk has a simple-path representative; exhaustive enumeration is feasible at this small size and provides an independent check rather
 than reusing Dijkstra's logic.

 A second seeded batch of 25 small undirected graphs (seed 3202027) checks bridges and articulation points. The implementation's
 output is compared against deletion-and-component-recount results: removing each candidate edge or vertex is tested, and the
 component count is compared with the original graph. This directly checks the structural definitions.

 Metamorphic properties
 Three conditional properties are tested on seeded graphs: (1) adding a directed edge cannot increase the unconstrained shortest-path
 cost; (2) increasing one edge weight cannot improve the shortest-path cost; and (3) consistently relabeling vertices cannot change
 shortest-path cost. These tests use fixed seeds 3202028, 3202029, and 3202030. The properties are applied only where their
 preconditions hold (nonnegative weights and corresponding origin/destination relabeling).

 Test result
  Validation item                                   Result

  Hand-checked edge cases                           8 included

  Random shortest-path graphs                       25 seeded graphs; all ordered pairs checked

  Random cut-structure graphs                       25 seeded graphs; deletion/recount comparison

  Metamorphic properties                            3 properties tested on seeded cases

  Automated test run                                11 tests passed


 The recorded local test command is python -m pytest -q. The student’s local run reported 11 passed in 0.12 seconds; a separate
 review run also passed all 11 tests. Test output is saved in tests/TEST_RESULTS.txt. The tests validate algorithm behavior on synthetic
 graphs; they do not prove that the source GTFS schedule is accurate or that inferred stop-level edges represent all real-world travel
 conditions.

 Independent route-cost verification
 For each real OD result, the route's total is independently recomputed by summing the minimum raw edge-row weight for each
 consecutive ordered endpoint pair. The recomputed totals match Dijkstra's result to floating-point precision. This is separate from the
 shortest-path search and catches path-sum or reporting mistakes.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                      Page 4
 5. Routing investigations
 Four deterministic OD investigations were selected, one per feed/mode. Within each mode, the origin is the stop with the largest number
 of outgoing service records; the destination is the reachable, distinct normalized stop name with the greatest shortest scheduled travel
 time from that origin. This rule creates reproducible coverage examples. It is not a measure of passenger demand, importance, or typical
 travel behavior.

  Mode               Origin                               Destination                     Shortest time (min)   Path vertices

  LIGHT_RAIL         Mt. Royal / MICA (Northbound)        Hamburg Street (Southbound)     23.000                12

  LOCAL_BUS          FAYETTE ST & GAY ST wb               BUSH ST & RUSSELL ST eb         41.908                45

  MARC               PENN STATION MARC sb                 WEST BALTIMORE MARC sb          8.000                 2

  METRO              MONDAWMIN STATION (METRO) sb         PENN NORTH STATION (METRO) nb   21.000                14



 LIGHT_RAIL: Mt. Royal / MICA (Northbound) (LIGHT_RAIL:7646) to Hamburg Street (Southbound) (LIGHT_RAIL:7685). Dijkstra gives
 23.000 minutes across 11 scheduled segments; independent edge-sum verification gives 23.000 minutes. The route's intermediate
 stops are listed in the machine-readable results manifest.

 LOCAL_BUS: FAYETTE ST & GAY ST wb (LOCAL_BUS:283) to BUSH ST & RUSSELL ST eb (LOCAL_BUS:13699). Dijkstra gives
 41.908 minutes across 44 scheduled segments; independent edge-sum verification gives 41.908 minutes. The route's intermediate
 stops are listed in the machine-readable results manifest.

 MARC: PENN STATION MARC sb (MARC:11980) to WEST BALTIMORE MARC sb (MARC:11981). Dijkstra gives 8.000 minutes
 across 1 scheduled segments; independent edge-sum verification gives 8.000 minutes. The route's intermediate stops are listed in the
 machine-readable results manifest.

 METRO: MONDAWMIN STATION (METRO) sb (METRO:7503) to PENN NORTH STATION (METRO) nb (METRO:7516). Dijkstra
 gives 21.000 minutes across 13 scheduled segments; independent edge-sum verification gives 21.000 minutes. The route's
 intermediate stops are listed in the machine-readable results manifest.

 Transfer-constrained result
 The Local Bus OD route is the informative constrained case. With a maximum of one route change and zero assumed transfer wait, the
 expanded-state algorithm returns 42.375 minutes and uses 1 route change(s). With a maximum of zero transfers, no route is feasible for
 this selected OD pair. This demonstrates why the last route and transfer count must be part of the state.

 For the same Local Bus route, assumed waits of 0, 5, and 10 minutes produce totals of 42.375, 47.375, and 52.375 minutes,
 respectively, with one route change. The wait values are scenario assumptions, not published wait observations. Light Rail, Metro, and
 MARC selected routes use zero route changes, so changing the wait penalty does not alter those totals.

 Interpretation
 These costs are sums of scheduled segment durations along the graph path. They omit headway-based waiting, transfer walking, fare
 gates, service frequency, traffic variability, and real-time delays. They should be described as scheduled in-vehicle segment-time path
 costs—not door-to-door journey estimates. The graph does not include intermodal transfer edges, so the four investigations are
 mode-specific.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                     Page 5
 6. Structural and operational resilience
 On the simple undirected projection, Tarjan's algorithm identifies 305 bridges and 304 articulation points. These are structural properties
 of the projection only. They are not guarantees about directed reachability, service availability, or failure of a specific mode. The graph
 has 7 weak components before intervention, with sizes 1043, 21, 15, 2, 2, 2, 2.

  Intervention                                                     Weak components         Reachable ordered pairs lost

  direction specific arc closure                                   7→7                     0

  critical bridge physical closure                                 7→8                     20

  noncritical nonbridge physical closure                           7→7                     11

  second bridge physical closure                                   7→8                     810

  selected route edge weight increase 50 percent                   7→7                     0



 Direction Specific Arc Closure. Remove direction LOCAL_BUS:14086 -> LOCAL_BUS:1601 while preserving the observed reverse
 direction LOCAL_BUS:1601 -> LOCAL_BUS:14086. Weak components: 7 → 7; directed reachable ordered pairs: 640,446 → 640,446;
 newly unreachable ordered pairs: 0.

 Critical Bridge Physical Closure. Remove bridge endpoint pair LIGHT_RAIL:7639 -- LIGHT_RAIL:7640, including all service records
 and directions. Weak components: 7 → 8; directed reachable ordered pairs: 640,446 → 640,426; newly unreachable ordered pairs: 20.

 Noncritical Nonbridge Physical Closure. Remove non-bridge endpoint pair LIGHT_RAIL:7676 -- LIGHT_RAIL:7677; the
 weak-component count should not increase. Weak components: 7 → 7; directed reachable ordered pairs: 640,446 → 640,435; newly
 unreachable ordered pairs: 11.

 Second Bridge Physical Closure. Remove a second real bridge endpoint pair LOCAL_BUS:10028 -- LOCAL_BUS:1064. Weak
 components: 7 → 8; directed reachable ordered pairs: 640,446 → 639,636; newly unreachable ordered pairs: 810.

 Selected Route Edge Weight Increase 50 Percent. Increase every parallel service weight on selected OD path edge
 LIGHT_RAIL:7646 -> LIGHT_RAIL:7648 by 50%; this is an assumed disruption, not an observed delay. Weak components: 7 → 7;
 directed reachable ordered pairs: 640,446 → 640,446; newly unreachable ordered pairs: 0.

 The direction-specific intervention removes one direction of the only bidirectional endpoint pair observed in the snapshot while
 preserving the reverse direction. It does not change the weak-component or total reachable-pair counts in this dataset. Removing a real
 bridge increases weak components. Removing a non-bridge leaves weak-component count unchanged, although directed reachability
 can still decline. A second bridge closure in the Local Bus subgraph creates a much larger loss of reachable ordered pairs. The weight
 increase is applied to an edge on the selected Light Rail OD path and increases that route from 23.0 to 24.0 minutes.

 Three disruption magnitudes
  Weight multiplier                    Baseline route (min)         Modified route (min)         Change (min)

  1.25×                                23.00                        23.50                        0.50

  1.50×                                23.00                        24.00                        1.00

  2.00×                                23.00                        25.00                        2.00


 The three magnitudes (1.25×, 1.50×, 2.00×) are applied to the same real directed edge used by the selected Light Rail OD path, with all
 parallel services for that direction modified. The complete OD route is recomputed after each change. The result shows a 0.5, 1.0, and
 2.0 minute increase, respectively. These are controlled hypothetical disruptions, not observed incidents.

 A separate four-vertex synthetic graph is included to explain cut behavior: S0—S1, S1—S2, S1—S3. Its three edges are bridges and S1
 is an articulation point. It is clearly labeled synthetic and is not included in the Baltimore dataset.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                       Page 6
 7. Uncertainty, limitations, and conclusion
 Travel-time sensitivity
  Mode / selected OD                         Baseline              +10%          +25%

  LIGHT_RAIL                                 23.00                 25.30         28.75

  LOCAL_BUS                                  41.91                 46.10         52.39

  MARC                                       8.00                  8.80          10.00

  METRO                                      21.00                 23.10         26.25


 The travel-time scenarios apply a uniform multiplier to every scheduled edge weight, holding the graph topology and route selection
 constant. At +10%, the four route costs rise by 10%; at +25%, they rise by 25%. This is expected from uniform scaling and is a
 deterministic sensitivity check, not a statistical estimate. Transfer waiting scenarios separately vary the assumed wait penalty per route
 change among 0, 5, and 10 minutes while holding the transfer cap at two.

 Data and model limitations
 First, the original retrieval timestamp of the uploaded ZIP snapshots is unavailable. The manifest records upload date and SHA-256
 hashes, but the student should add the original download date if it can be verified from their download history. Second, GTFS schedule
 times are not observed vehicle travel times. The Local Bus feed contains extremely short scheduled segment values (minimum 1
 second); they are preserved as source values and flagged rather than corrected without evidence. Third, service date selection affects
 active trips and the resulting topology. Fourth, the geographic rectangle excludes stops outside the boundary and can cut off trips at the
 boundary.

 Fifth, feed-specific stop IDs are kept separate. No intermodal transfer edges are inferred from coordinate proximity or similar names.
 The graph therefore has disconnected mode-specific components and the constrained transfer algorithm counts route_id changes within
 a feed only. Sixth, baseline weights omit waiting, walking, transfer time, and operational disruption; constrained scenarios add only an
 assumed route-change penalty. Seventh, the bridge/articulation results describe a simple undirected projection that discards direction,
 mode, and service multiplicity.

 Conclusion
 The supplied MTA GTFS snapshots produce a real, reproducible network exceeding the assignment's minimum dataset size: 1,087
 vertices, 1,296 physical endpoint pairs, and four modes. The project provides canonical vertex and edge tables, source hashes,
 adjacency representations, direct graph-algorithm implementations, seeded validation, four mode-specific routing investigations,
 constrained routing, resilience interventions, and sensitivity experiments. The main robust findings are the structural cut results for the
 declared projection and the algorithm validation on synthetic test graphs. Route costs and transfer conclusions remain dependent on
 scheduled data, boundary choice, and explicit modeling assumptions.

 Reproduction
 From the project root, install dependencies with python -m pip install -r requirements.txt. Rebuild the dataset with python -m
 src.build_dataset --date 2026-12-03; rerun analysis with python -m src.experiments; run tests with python -m pytest -q; launch the
 application with streamlit run app.py. The raw feed ZIPs are included in data/raw, so a live feed download is not required to reproduce
 this snapshot. The interactive application lets a user select an OD pair, inspect BFS/DFS, run unconstrained and transfer-limited routing,
 visualize modes and scheduled weights, remove vertices/edges, edit weights, and recompute routes.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                         Page 7
 References and machine-readable provenance
 Maryland Department of Transportation Maryland Transit Administration. Developer Resources and GTFS static feeds.
 https://www.mta.maryland.gov/developer-resources
 Local Bus GTFS feed: https://feeds.mta.maryland.gov/gtfs/local-bus

 Light Rail GTFS feed: https://feeds.mta.maryland.gov/gtfs/light-rail

 Metro Subway GTFS feed: https://feeds.mta.maryland.gov/gtfs/metro

 MARC GTFS feed: https://feeds.mta.maryland.gov/gtfs/marc

 GTFS tables used: stops.txt, routes.txt, trips.txt, stop_times.txt, calendar.txt, and calendar_dates.txt. Service activity is evaluated using
 the selected date and GTFS calendar exceptions. Stop sequences are sorted by trip_id and stop_sequence; only adjacent rows are
 considered for an edge.

 Source snapshot hashes (SHA-256):
  Feed                            SHA-256

  LOCAL_BUS                       249706d76e1e926a07905c7781226147c0b7950ff6812ad8d51187a5651bfb92

  LIGHT_RAIL                      b5882b14720f5014009f9864882653220f9aba579d484941a13f2e33d07a08af

  METRO                           2b460ffab52a6a5e8a185094a7eac877740e23495507c8c0034cbf9b0ba3b4fb

  MARC                            abfef0a980903baf55fad38d90f73a52615050745f2be0ff6e7129df949651e5



 The machine-readable source_manifest.json records feed URLs, filenames, hashes, byte sizes, acquisition method, upload date, and
 the unknown original retrieval timestamp. build_summary.json records the study boundary, service date, counts, density, storage
 measures, feed filtering statistics, and limitations. analysis_results.json contains route paths and costs, independently recomputed
 totals, constrained-routing outputs, sensitivity scenarios, interventions, and cut results. The canonical CSVs and JSON results are
 indexed by results_manifest.json, which records artifact hashes.

 No real-time GTFS-RT feed or live vehicle position is used. No stop-to-stop link, transfer, travel time, route output, or disruption is
 invented. Synthetic graphs are used only for algorithm tests and the explicitly labeled cut demonstration.




COSC 320 · Independent Baltimore Transportation Network Analysis                                                                           Page 8
