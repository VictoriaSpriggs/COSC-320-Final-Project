"""Build the final 7-page COSC 320 report plus one references/manifest page."""
from pathlib import Path
import json, pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, KeepTogether)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "report" / "FINAL_REPORT.pdf"
summary = json.loads((DATA / "build_summary.json").read_text())
results = json.loads((DATA / "analysis_results.json").read_text())
manifest = json.loads((DATA / "source_manifest.json").read_text())
v = pd.read_csv(DATA / "vertices.csv").fillna("")
e = pd.read_csv(DATA / "edges.csv").fillna("")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle(name="SubTitle", parent=styles["Normal"], fontSize=10, leading=14, alignment=TA_CENTER, textColor=colors.HexColor("#444444"), spaceAfter=6))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontSize=15, leading=18, spaceBefore=2, spaceAfter=8))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontSize=10.5, leading=13, spaceBefore=5, spaceAfter=4))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=8.5, leading=11, spaceAfter=5))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontSize=7.2, leading=9, spaceAfter=3))
styles.add(ParagraphStyle(name="Captionx", parent=styles["BodyText"], fontSize=7.2, leading=9, textColor=colors.HexColor("#444444"), spaceAfter=4))
styles.add(ParagraphStyle(name="TableHeadx", parent=styles["BodyText"], fontSize=7.2, leading=8.5, textColor=colors.white))

story=[]
def P(txt, style="Bodyx"):
    story.append(Paragraph(txt, styles[style]))
def H(txt): P(txt,"H1x")
def H2(txt): P(txt,"H2x")
def T(data, widths=None, header=True, font=7.2):
    tab=Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds=[("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#BBBBBB")),
          ("VALIGN",(0,0),(-1,-1),"TOP"),
          ("LEFTPADDING",(0,0),(-1,-1),4), ("RIGHTPADDING",(0,0),(-1,-1),4),
          ("TOPPADDING",(0,0),(-1,-1),3), ("BOTTOMPADDING",(0,0),(-1,-1),3),
          ("FONTSIZE",(0,0),(-1,-1),font)]
    if header:
        cmds += [("BACKGROUND",(0,0),(-1,0),colors.HexColor("#334155")),
                 ("TEXTCOLOR",(0,0),(-1,0),colors.white),
                 ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold")]
    tab.setStyle(TableStyle(cmds)); story.append(tab); story.append(Spacer(1,5))

def page_footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica",7)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(0.65*inch,0.42*inch,"COSC 320 · Independent Baltimore Transportation Network Analysis")
    canvas.drawRightString(7.85*inch,0.42*inch,f"Page {doc.page}")
    canvas.restoreState()

P("COSC 320 — FALL 2026 FINAL PROJECT", "SubTitle")
P("Independent Baltimore Transportation Network Analysis", "CoverTitle")
P("Graph theory, scheduled transit data, routing, and resilience", "SubTitle")
P("Student: Victoria Spriggs | Individual project | Submission date: December 3, 2026", "SubTitle")
P("GitHub: https://github.com/VictoriaSpriggs/COSC-320-Final-Project", "SubTitle")
H("1. Introduction and study area")
P("This project constructs a directed weighted graph from four Maryland Department of Transportation Maryland Transit Administration (MDOT MTA) General Transit Feed Specification (GTFS) static feeds: Local Bus, Light Rail, Metro Subway, and MARC. The study boundary is a Baltimore City-centered rectangle: latitude 39.27–39.33 and longitude −76.66–−76.57. The rectangle is an explicit project filter, not an official MTA service boundary. The selected GTFS service date is December 3, 2026.")
P("A vertex represents a feed-qualified stop record. The unique key combines the feed/mode with the GTFS stop_id, for example <b>METRO:7503</b>. This avoids silently merging stop IDs from separate feeds. Each vertex record includes the source stop ID, stop name, GTFS location_type, a derived stop/station label, latitude, longitude, and source feed URL. Stops are retained only when they occur in at least one qualifying consecutive-stop movement on the selected service date.")
P("A directed edge is derived only from two consecutive stop_time rows in an actual trip whose service_id is active on the selected date. Both endpoints must lie inside the study rectangle. The segment duration is next-stop arrival time minus previous-stop departure time, falling back to the available arrival/departure field when one is blank. Nonpositive or malformed durations are excluded. This prevents the algorithm from inventing a direct connection between two in-area stops when an out-of-area stop lies between them in the trip sequence.")
H2("Dataset size and minimums")
T([["Measure","Observed result","Assignment minimum"],
   ["Distinct vertices",f"{summary['vertex_count']:,}","30"],
   ["Physical endpoint pairs",f"{summary['physical_connection_count']:,}","50"],
   ["Transportation modes",str(len(summary['modes'])),"2"],
   ["Directed service records",f"{summary['directed_arc_record_count']:,}","—"]], [2.1*inch,2.0*inch,2.0*inch])
P("The dataset exceeds the stated numeric minimums. The four feed subgraphs are not connected to one another: no cross-feed transfer edge is inferred because the supplied feeds do not establish that similarly located stops are the same platform or that a safe, usable pedestrian transfer exists. The graph therefore represents a union of mode-specific scheduled networks, not a fully integrated multimodal journey planner.","Captionx")
P("The project uses scheduled in-vehicle segment times rather than observed vehicle telemetry. Results are not door-to-door travel times and should not be interpreted as passenger itineraries.")
story.append(PageBreak())

H("2. Data provenance and graph formulation")
P("Source feeds were supplied as ZIP files by the student and copied unchanged into data/raw. The exact original download time was not embedded in the ZIPs; the manifest records the student upload date (December 3, 2026) separately and explicitly marks the original retrieval timestamp as unknown. SHA-256 hashes identify the exact local snapshots used. The source manifest and edge rows preserve the official feed URL, source filename, route_id, trip IDs, service date, and weight derivation method.")
mode_rows=[["Mode","Stops","Edge records","Routes in selected service"]]
for mode in ["LOCAL_BUS","LIGHT_RAIL","METRO","MARC"]:
    mode_rows.append([mode, str(int((v["mode"]==mode).sum())), str(int((e['mode']==mode).sum())), str(int(e.loc[e['mode']==mode,'route_id'].nunique()))])
T(mode_rows,[1.5*inch,1.0*inch,1.25*inch,2.0*inch])
H2("Formal model")
P("Let G=(V,A,w) be a directed weighted multigraph. V is the set of 1,087 feed-qualified GTFS stop records. A contains 1,980 directed service records, each identified by its ordered endpoint pair, mode, and route_id. w(a) is the median scheduled segment duration in minutes among active trips for that directed endpoint/mode/route combination. Repeated trips are observations used to estimate one route-level edge weight; they are not counted as separate physical links.")
P("A physical connection is an unordered endpoint pair {u,v}; all directions, modes, and route-level services sharing that pair count once. The data contain 1,297 unique directed endpoint pairs and 1,296 unordered physical pairs. Parallel service records remain separate in the adjacency list and algorithm graph. In the adjacency matrix, the cell M[u,v] stores the minimum scheduled time across parallel records for that ordered pair. A missing arc is represented by INF, not zero.")
H2("Density, connectivity, and storage")
P(f"Directed simple-graph density is |A_simple|/(|V|(|V|−1)) = 1,297/(1,087×1,086) = {summary['directed_simple_density']:.6f}. The simple undirected projection has 7 weak components with sizes {', '.join(map(str,results['weak_component_sizes_descending']))}. Directed reachability contains {results['directed_reachable_ordered_pair_count']:,} ordered reachable stop pairs (u,v), u ≠ v.")
P("The dense matrix representation contains 1,181,569 cells (|V|² = 1,087²) and is 4.76 MB as CSV. The adjacency list has 1,980 service entries and is 0.23 MB as JSON. Matrix storage is O(|V|²); adjacency-list storage is O(|V|+|A|). Because density is approximately 0.11%, the adjacency list is the more space-efficient representation for traversal and shortest paths.")
P("The matrix is generated from the same canonical vertices.csv and edges.csv as the adjacency list. It is a minimum-cost simple directed view and intentionally loses route identity and parallel-service detail. The adjacency list retains those details for transfer-constrained routing.")
P("Weights are published schedule-derived values, not measured real-time durations. The median reduces sensitivity to individual trip records but does not remove schedule interpolation, dwell, traffic, or timetable anomalies. The minimum bus segment is 1 second; 211 bus edge records are under 0.5 minute and 1,052 are under 1 minute. Very short published segments are retained and flagged as a data-quality limitation rather than silently corrected.","Captionx")
story.append(PageBreak())

H("3. Algorithm implementations and mathematical reasoning")
P("The graph algorithms are implemented directly in src/transport_graph.py. No graph-library algorithm is used for BFS, DFS, Dijkstra, bridges, articulation points, or constrained shortest paths. The graph constructor rejects non-finite and negative edge weights, while zero-weight edges are allowed.")
H2("BFS and DFS")
P("Breadth-first search uses a FIFO queue and a visited set. It visits each reachable vertex once and explores vertices in nondecreasing number of edges from the start. Depth-first search uses an explicit stack and visited set. Neighbor lists are sorted, and DFS pushes them in reverse order so the resulting traversal is deterministic. Both algorithms handle disconnected graphs by returning only the start vertex's reachable component. Their adjacency-list running time is O(|V|+|A|).")
H2("Priority-queue Dijkstra")
P("Dijkstra uses a binary min-heap of tentative distances. When a vertex u is removed from the heap with its current smallest distance, it is settled. The loop invariant is: every settled vertex has its true shortest-path distance from the source; each unsettled dist[v] is the best cost of any discovered path to v. Since all weights are nonnegative, any alternative path reaching u later must have cost at least the extracted distance, so settling u is safe. Relaxing outgoing edges preserves the invariant. The implementation ignores stale heap entries and only replaces a predecessor on a strictly lower cost, making equal-cost tie resolution deterministic under sorted adjacency and heap ordering. Complexity is O(|V| + |A| log(1+|A|)) with lazy heap entries; for a simple graph this is commonly written O((|V|+|A|) log |V|).")
P("Negative weights invalidate the settling argument. Counterexample: s→a has weight 2, s→b has weight 5, and b→a has weight −10. Dijkstra can settle a at 2 before discovering the true path s→b→a of cost −5. The implementation therefore raises ValueError for negative weights. Zero weights are valid and tested.")
H2("Bridges and articulation points")
P("Bridge and articulation detection runs on a simple undirected projection: directions, modes, and duplicate service records are collapsed into one unordered endpoint pair. In DFS, tin[u] is the discovery time and low[u] is the earliest discovery time reachable from u's subtree using tree edges and at most one back edge. For a DFS tree edge (u,v), the edge is a bridge iff low[v] > tin[u]. A non-root u is an articulation point if a child v has low[v] ≥ tin[u]. A DFS root is an articulation point iff it has more than one DFS-tree child. The recurrence is low[u] = min(tin[u], tin[b] for back-edge neighbors b, low[v] for DFS children v). The strict versus non-strict comparisons distinguish whether a subtree can reconnect to the parent itself or an ancestor.")
P("The projection contains no parallel undirected edges, preventing duplicate bus services or opposite-direction arcs from hiding a true bridge or creating a false one. Tarjan low-link detection is O(|V|+|E_p|), where E_p is the unique undirected endpoint set.")
H2("Constrained routing")
P("The expanded-state algorithm stores (stop, last_route_id, transfers_used). Changing route_id between consecutive edge records adds one transfer; the first boarding does not. Transitions exceeding the selected transfer limit are discarded. A nonnegative assumed wait penalty may be added at each route change. Dijkstra is run on this expanded state graph. Ordinary Dijkstra on stops alone cannot enforce a transfer cap because the best arrival at a stop may have a different previous route or transfer count. This transfer model covers route changes within a feed; cross-feed transfers are not represented.")
story.append(PageBreak())

H("4. Validation and verification")
P("The test suite is in tests/test_algorithms.py. It includes eight hand-checked edge-case graphs: an isolated vertex, a single edge, disconnected components, a zero-weight edge, competing routes, parallel services, an articulation point, and a negative-weight rejection case. Additional tests verify BFS/DFS reachability, deterministic equal-cost tie handling, route-change transfer counting, and transfer-wait penalties.")
P("Twenty-five seeded random directed graphs (seed 3202026; 2–8 vertices) are tested for all source/destination pairs. Dijkstra costs are compared with a separately implemented exhaustive simple-path oracle. Because the test graphs have nonnegative weights, a shortest walk has a simple-path representative; exhaustive enumeration is feasible at this small size and provides an independent check rather than reusing Dijkstra's logic.")
P("A second seeded batch of 25 small undirected graphs (seed 3202027) checks bridges and articulation points. The implementation's output is compared against deletion-and-component-recount results: removing each candidate edge or vertex is tested, and the component count is compared with the original graph. This directly checks the structural definitions.")
H2("Metamorphic properties")
P("Three conditional properties are tested on seeded graphs: (1) adding a directed edge cannot increase the unconstrained shortest-path cost; (2) increasing one edge weight cannot improve the shortest-path cost; and (3) consistently relabeling vertices cannot change shortest-path cost. These tests use fixed seeds 3202028, 3202029, and 3202030. The properties are applied only where their preconditions hold (nonnegative weights and corresponding origin/destination relabeling).")
H2("Test result")
T([["Validation item","Result"],
   ["Hand-checked edge cases","8 included"],
   ["Random shortest-path graphs","25 seeded graphs; all ordered pairs checked"],
   ["Random cut-structure graphs","25 seeded graphs; deletion/recount comparison"],
   ["Metamorphic properties","3 properties tested on seeded cases"],
   ["Automated test run","11 tests passed"]],[2.3*inch,3.4*inch])
P("The recorded local test command is <b>python -m pytest -q</b>. The student’s local run reported 11 passed in 0.12 seconds; a separate review run also passed all 11 tests. Test output is saved in tests/TEST_RESULTS.txt. The tests validate algorithm behavior on synthetic graphs; they do not prove that the source GTFS schedule is accurate or that inferred stop-level edges represent all real-world travel conditions.")
H2("Independent route-cost verification")
P("For each real OD result, the route's total is independently recomputed by summing the minimum raw edge-row weight for each consecutive ordered endpoint pair. The recomputed totals match Dijkstra's result to floating-point precision. This is separate from the shortest-path search and catches path-sum or reporting mistakes.")
story.append(PageBreak())

H("5. Routing investigations")
P("Four deterministic OD investigations were selected, one per feed/mode. Within each mode, the origin is the stop with the largest number of outgoing service records; the destination is the reachable, distinct normalized stop name with the greatest shortest scheduled travel time from that origin. This rule creates reproducible coverage examples. It is not a measure of passenger demand, importance, or typical travel behavior.")
route_rows=[["Mode","Origin","Destination","Shortest time (min)","Path vertices"]]
for r in results['routing_investigations']:
    route_rows.append([r['mode'],r['origin_name'],r['destination_name'],f"{r['cost_min']:.3f}",str(len(r['path']))])
T(route_rows,[0.9*inch,1.7*inch,1.7*inch,1.0*inch,0.7*inch],font=6.5)
for r in results['routing_investigations']:
    P(f"<b>{r['mode']}:</b> {r['origin_name']} ({r['origin']}) to {r['destination_name']} ({r['destination']}). Dijkstra gives {r['cost_min']:.3f} minutes across {len(r['path'])-1} scheduled segments; independent edge-sum verification gives {r['independently_recomputed_cost_min']:.3f} minutes. The route's intermediate stops are listed in the machine-readable results manifest.")
H2("Transfer-constrained result")
local = next((x for x in results['transfer_wait_sensitivity_scenarios'] if x['mode']=='LOCAL_BUS' and x['assumed_wait_penalty_per_transfer_min']==0), None)
if local:
    P(f"The Local Bus OD route is the informative constrained case. With a maximum of one route change and zero assumed transfer wait, the expanded-state algorithm returns {local['total_cost_min_including_assumed_wait']:.3f} minutes and uses {local['transfers_used']} route change(s). With a maximum of zero transfers, no route is feasible for this selected OD pair. This demonstrates why the last route and transfer count must be part of the state.")
P("For the same Local Bus route, assumed waits of 0, 5, and 10 minutes produce totals of 42.375, 47.375, and 52.375 minutes, respectively, with one route change. The wait values are scenario assumptions, not published wait observations. Light Rail, Metro, and MARC selected routes use zero route changes, so changing the wait penalty does not alter those totals.")
H2("Interpretation")
P("These costs are sums of scheduled segment durations along the graph path. They omit headway-based waiting, transfer walking, fare gates, service frequency, traffic variability, and real-time delays. They should be described as scheduled in-vehicle segment-time path costs—not door-to-door journey estimates. The graph does not include intermodal transfer edges, so the four investigations are mode-specific.")
story.append(PageBreak())

H("6. Structural and operational resilience")
P(f"On the simple undirected projection, Tarjan's algorithm identifies {results['bridge_count']} bridges and {results['articulation_point_count']} articulation points. These are structural properties of the projection only. They are not guarantees about directed reachability, service availability, or failure of a specific mode. The graph has {results['weak_component_count']} weak components before intervention, with sizes {', '.join(map(str,results['weak_component_sizes_descending']))}.")
intervention_rows=[["Intervention","Weak components","Reachable ordered pairs lost"]]
for x in results['five_interventions']:
    intervention_rows.append([x['name'].replace('_',' '),f"{x['weak_components_before']} → {x['weak_components_after']}",str(x['newly_unreachable_ordered_pairs'])])
T(intervention_rows,[2.9*inch,1.3*inch,1.5*inch],font=6.6)
for x in results['five_interventions']:
    P(f"<b>{x['name'].replace('_',' ').title()}.</b> {x['description']} Weak components: {x['weak_components_before']} → {x['weak_components_after']}; directed reachable ordered pairs: {x['directed_reachable_ordered_pairs_before']:,} → {x['directed_reachable_ordered_pairs_after']:,}; newly unreachable ordered pairs: {x['newly_unreachable_ordered_pairs']:,}.")
P("The direction-specific intervention removes one direction of the only bidirectional endpoint pair observed in the snapshot while preserving the reverse direction. It does not change the weak-component or total reachable-pair counts in this dataset. Removing a real bridge increases weak components. Removing a non-bridge leaves weak-component count unchanged, although directed reachability can still decline. A second bridge closure in the Local Bus subgraph creates a much larger loss of reachable ordered pairs. The weight increase is applied to an edge on the selected Light Rail OD path and increases that route from 23.0 to 24.0 minutes.")
H2("Three disruption magnitudes")
mag_rows=[["Weight multiplier","Baseline route (min)","Modified route (min)","Change (min)"]]
for x in results['three_disruption_magnitudes']:
    mag_rows.append([f"{x['multiplier']:.2f}×",f"{x['baseline_route_cost_min']:.2f}",f"{x['modified_route_cost_min']:.2f}",f"{x['change_min']:.2f}"])
T(mag_rows,[1.5*inch,1.5*inch,1.5*inch,1.3*inch])
P("The three magnitudes (1.25×, 1.50×, 2.00×) are applied to the same real directed edge used by the selected Light Rail OD path, with all parallel services for that direction modified. The complete OD route is recomputed after each change. The result shows a 0.5, 1.0, and 2.0 minute increase, respectively. These are controlled hypothetical disruptions, not observed incidents.")
P("A separate four-vertex synthetic graph is included to explain cut behavior: S0—S1, S1—S2, S1—S3. Its three edges are bridges and S1 is an articulation point. It is clearly labeled synthetic and is not included in the Baltimore dataset.")
story.append(PageBreak())

H("7. Uncertainty, limitations, and conclusion")
H2("Travel-time sensitivity")
base=results['weight_scenarios']['baseline']; plus10=results['weight_scenarios']['scheduled_plus_10_percent']; plus25=results['weight_scenarios']['scheduled_plus_25_percent']
scenario_rows=[["Mode / selected OD","Baseline","+10%","+25%"]]
for i,r in enumerate(results['routing_investigations']):
    scenario_rows.append([r['mode'],f"{base[i]:.2f}",f"{plus10[i]:.2f}",f"{plus25[i]:.2f}"])
T(scenario_rows,[2.0*inch,1.0*inch,1.0*inch,1.0*inch])
P("The travel-time scenarios apply a uniform multiplier to every scheduled edge weight, holding the graph topology and route selection constant. At +10%, the four route costs rise by 10%; at +25%, they rise by 25%. This is expected from uniform scaling and is a deterministic sensitivity check, not a statistical estimate. Transfer waiting scenarios separately vary the assumed wait penalty per route change among 0, 5, and 10 minutes while holding the transfer cap at two.")
H2("Data and model limitations")
P("First, the original retrieval timestamp of the uploaded ZIP snapshots is unavailable. The manifest records upload date and SHA-256 hashes, but the student should add the original download date if it can be verified from their download history. Second, GTFS schedule times are not observed vehicle travel times. The Local Bus feed contains extremely short scheduled segment values (minimum 1 second); they are preserved as source values and flagged rather than corrected without evidence. Third, service date selection affects active trips and the resulting topology. Fourth, the geographic rectangle excludes stops outside the boundary and can cut off trips at the boundary.")
P("Fifth, feed-specific stop IDs are kept separate. No intermodal transfer edges are inferred from coordinate proximity or similar names. The graph therefore has disconnected mode-specific components and the constrained transfer algorithm counts route_id changes within a feed only. Sixth, baseline weights omit waiting, walking, transfer time, and operational disruption; constrained scenarios add only an assumed route-change penalty. Seventh, the bridge/articulation results describe a simple undirected projection that discards direction, mode, and service multiplicity.")
H2("Conclusion")
P("The supplied MTA GTFS snapshots produce a real, reproducible network exceeding the assignment's minimum dataset size: 1,087 vertices, 1,296 physical endpoint pairs, and four modes. The project provides canonical vertex and edge tables, source hashes, adjacency representations, direct graph-algorithm implementations, seeded validation, four mode-specific routing investigations, constrained routing, resilience interventions, and sensitivity experiments. The main robust findings are the structural cut results for the declared projection and the algorithm validation on synthetic test graphs. Route costs and transfer conclusions remain dependent on scheduled data, boundary choice, and explicit modeling assumptions.")
H2("Reproduction")
P("From the project root, install dependencies with <b>python -m pip install -r requirements.txt</b>. Rebuild the dataset with <b>python -m src.build_dataset --date 2026-12-03</b>; rerun analysis with <b>python -m src.experiments</b>; run tests with <b>python -m pytest -q</b>; launch the application with <b>streamlit run app.py</b>. The raw feed ZIPs are included in data/raw, so a live feed download is not required to reproduce this snapshot. The interactive application lets a user select an OD pair, inspect BFS/DFS, run unconstrained and transfer-limited routing, visualize modes and scheduled weights, remove vertices/edges, edit weights, and recompute routes.")
story.append(PageBreak())

H("References and machine-readable provenance")
P("Maryland Department of Transportation Maryland Transit Administration. Developer Resources and GTFS static feeds. https://www.mta.maryland.gov/developer-resources", "Bodyx")
for mode, url in [("Local Bus", "https://feeds.mta.maryland.gov/gtfs/local-bus"),
                  ("Light Rail", "https://feeds.mta.maryland.gov/gtfs/light-rail"),
                  ("Metro Subway", "https://feeds.mta.maryland.gov/gtfs/metro"),
                  ("MARC", "https://feeds.mta.maryland.gov/gtfs/marc")]:
    P(f"<b>{mode} GTFS feed:</b> {url}","Smallx")
P("GTFS tables used: stops.txt, routes.txt, trips.txt, stop_times.txt, calendar.txt, and calendar_dates.txt. Service activity is evaluated using the selected date and GTFS calendar exceptions. Stop sequences are sorted by trip_id and stop_sequence; only adjacent rows are considered for an edge.")
P("Source snapshot hashes (SHA-256):", "H2x")
hash_rows=[["Feed","SHA-256"]]
for mode, info in manifest['feeds'].items():
    hash_rows.append([mode,info['sha256']])
T(hash_rows,[1.4*inch,5.0*inch],font=6.4)
P("The machine-readable source_manifest.json records feed URLs, filenames, hashes, byte sizes, acquisition method, upload date, and the unknown original retrieval timestamp. build_summary.json records the study boundary, service date, counts, density, storage measures, feed filtering statistics, and limitations. analysis_results.json contains route paths and costs, independently recomputed totals, constrained-routing outputs, sensitivity scenarios, interventions, and cut results. The canonical CSVs and JSON results are indexed by results_manifest.json, which records artifact hashes.")
P("No real-time GTFS-RT feed or live vehicle position is used. No stop-to-stop link, transfer, travel time, route output, or disruption is invented. Synthetic graphs are used only for algorithm tests and the explicitly labeled cut demonstration.")

doc=SimpleDocTemplate(str(OUT),pagesize=letter,rightMargin=.62*inch,leftMargin=.62*inch,topMargin=.58*inch,bottomMargin=.68*inch,title="COSC 320 Baltimore Transportation Network Analysis")
doc.build(story,onFirstPage=page_footer,onLaterPages=page_footer)
print(OUT)
