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

## GitHub instructions

The assignment requires the Canvas group to determine the private GitHub repository. Because this is a solo project, ask the instructor which Team01–Team12 group/repository to use or whether an individual repository will be assigned. **Do not create a separate repository before receiving instructions.** After the instructor assigns access, use the repository invitation and push this folder from your own GitHub account.

```bash
git status
git add README.md requirements.txt .gitignore src tests app.py docs report data CONTRIBUTIONS.md AI_USAGE.md PROJECT_STATUS.md
git commit -m "Complete Baltimore transit graph analysis project"
git push
```

## Remaining student-only items

- Review/rewrite and be able to explain every algorithm and mathematical argument. The assignment says algorithm implementation, data verification, and mathematical reasoning must be the student's independent work; this package was AI-assisted and must not be represented as independently authored without your own work and instructor-policy compliance.
- Verify the original feed download date if available in your browser/download history and update the manifest.
- Ask the instructor about solo Canvas group registration and repository assignment.
- Complete and sign `CONTRIBUTIONS.md` truthfully.
- Record your own narrated MP4 code walkthrough and application demo (maximum 20 minutes). An outline is in `VIDEO_WALKTHROUGH.md`.
- Submit the final ZIP through Canvas after the student-only items are completed.

## Official data source

MDOT MTA Developer Resources: https://www.mta.maryland.gov/developer-resources
MDOT MTA GTFS static feed URLs are listed in `data/processed/source_manifest.json`.
