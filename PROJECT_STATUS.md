# Project Development Log

## November 27 — Data Collection

- Collected MDOT MTA GTFS datasets for Local Bus, Light Rail, Metro Subway, and MARC.
- Examined stop records, routes, trip schedules, and service availability.
- Established the geographic boundaries and graph modeling requirements.

## November 28 — Data Processing and Graph Construction

- Processed raw GTFS files into standardized vertex and edge datasets.
- Constructed the directed, weighted transportation graph.
- Generated adjacency-list and adjacency-matrix representations.
- Established travel-time weights and documented data sources.

## November 29 — Graph Algorithm Implementation

- Implemented breadth-first search and depth-first search.
- Implemented priority-queue Dijkstra's algorithm.
- Developed constrained shortest-path routing.
- Implemented bridge detection, articulation point detection, and component counting.

## November 30 — Testing and Mathematical Analysis

- Developed eight hand-checked graph test cases.
- Generated 25 seeded random shortest-path graphs and 25 cut-verification graphs.
- Evaluated three metamorphic properties.
- Reviewed algorithm correctness, mathematical assumptions, and computational complexity.

## December 1 — Routing and Resilience Experiments

- Conducted four mode-specific origin-destination investigations.
- Recomputed route travel-time totals.
- Evaluated five network interventions.
- Analyzed three waiting-time scenarios, three travel-time scenarios, and three disruption magnitudes.

## December 2 — Application Development

- Developed the interactive Streamlit interface.
- Integrated graph visualization, route planning, and traversal algorithms.
- Added graph modification and resilience analysis controls.
- Tested application functionality and resolved implementation issues.

## December 3 — Final Testing and Documentation

- Executed the automated test suite, with all 11 tests passing.
- Finalized the seven-page technical report and references.
- Updated repository documentation and execution instructions.
- Reviewed experimental results and documented model limitations.

## Remaining Tasks

- Record the narrated application demonstration and code walkthrough.
- Verify final repository contents.
- Package and submit project deliverables through Canvas.

## Model Limitations

The graph preserves feed-qualified stop identifiers without inferring undocumented cross-feed transfers. Travel-time weights represent scheduled transportation times rather than real-time observations.

## Development Tools and Originality

All source code, mathematical arguments, experimental analyses, and documentation were developed independently without generative AI assistance.