# Baltimore Public Transit Network Analysis — COSC 320 Fall 2026

**Individual project working package** using student-supplied official MDOT MTA GTFS static feed snapshots. The data, analysis, tests, report, and Streamlit application are included.

## Current dataset

- Study boundary: latitude 39.27–39.33, longitude −76.66–−76.57 (Baltimore City-centered project rectangle)
- GTFS service date: 2026-12-03
- 1,087 feed-qualified stop vertices
- 1,980 directed service-record edges
- 1,296 distinct physical endpoint pairs
- 4 modes: Local Bus, Light Rail, Metro Subway, MARC
- 7 weak components in the simple undirected projection

The network exceeds the assignment's numerical minimums. It is **not** a fully integrated multimodal transfer graph: feed-specific stop IDs are kept separate, and no cross-feed transfer edges are invented. The four mode subgraphs are therefore not connected to each other.

## Project files

- `data/raw/`: original uploaded GTFS ZIP snapshots, copied unchanged
- `data/processed/vertices.csv`, `edges.csv`: canonical dataset
- `data/processed/adjacency_list.json`, `adjacency_matrix_min_minutes.csv`: generated representations
- `data/processed/source_manifest.json`: source URLs, SHA-256 hashes, upload date, and acquisition caveat
- `data/processed/build_summary.json`: graph counts, density, storage, filters, and limitations
- `data/processed/analysis_results.json`: routes, verification, constrained routing, sensitivity, and interventions
- `data/processed/results_manifest.json`: hashes and summary of generated result files
- `src/transport_graph.py`: BFS, DFS, Dijkstra, constrained Dijkstra, bridges, articulation points, oracle, component counting
- `src/build_dataset.py`: reproducible GTFS parser and graph builder
- `src/experiments.py`: reproducible routing and resilience analyses
- `tests/`: automated tests and latest test log
- `app.py`: interactive Streamlit application
- `docs/PROOFS.md`: algorithm arguments and synthetic trace
- `report/FINAL_REPORT.pdf`: seven-page report plus references page
- `report/FINAL_REPORT.md`: report text

## Setup (VS Code is recommended, not required)

Install Python 3.10+, Git, and optionally Visual Studio Code. Open this folder in VS Code using **File → Open Folder**, then choose **Terminal → New Terminal**.

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Rebuild and verify the data

The four raw feed ZIPs are included, so rebuilding this snapshot does not require internet access:

```bash
python -m src.build_dataset --date 2026-12-03
python -m src.experiments
python -m pytest -q
```

The latest test run: **11 passed**. Results are written to `data/processed/`.

## Run the interactive application

```bash
streamlit run app.py
```

The app provides route selection, shortest-path and transfer-limited routing, BFS/DFS demonstrations, a mode-colored stop/connection map, bridge/articulation results, vertex and edge removal, weight editing, and route recomputation.

## Important interpretation limits

1. Edge weights are medians of scheduled in-vehicle segment times, not live or observed travel times. They exclude waiting, transfer walking, and service delays.
2. The uploaded ZIPs do not contain their original download timestamp. The manifest records the student upload date (2026-12-03) and SHA-256 hashes but does not pretend this is the original retrieval date.
3. Very short schedule-derived bus segments are preserved as supplied and documented as a quality concern.
4. No cross-feed transfer edges are inferred from stop-name or coordinate similarity. Constrained routing counts route_id changes within a feed only.
5. The bridge/articulation results apply to the simple undirected projection, not directed or mode-specific failure guarantees.

## Repository and submission

Student: Victoria Spriggs (individual project). Instructor-approved repository:
https://github.com/VictoriaSpriggs/COSC-320-Final-Project

To update the repository after reviewing changes:

```bash
git status
git add .
git commit -m "Update project files"
git push origin main
```

Run `python -m src.create_manifest` after final edits to refresh artifact hashes.
The application launched successfully on the student's Mac; the local test run reported 11 passed in 0.12 seconds. Feature checks were reported completed by the student; detailed screenshots of those checks were not supplied.

Before submission, complete independent algorithm implementation and mathematical verification, confirm original feed retrieval dates if available, review and sign the contribution record, and record the narrated MP4 (maximum 20 minutes). Submit the complete ZIP through Canvas, excluding `.git`, `.venv`, caches and credentials. See `AI_USAGE.md` for the scope of AI assistance.

## Official data source

MDOT MTA Developer Resources: https://www.mta.maryland.gov/developer-resources
MDOT MTA GTFS static feed URLs are listed in `data/processed/source_manifest.json`.
