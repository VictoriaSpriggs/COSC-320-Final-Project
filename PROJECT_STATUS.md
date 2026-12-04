# Project status — 2026-12-03

## Built in this package
- Parsed the four student-supplied MDOT MTA GTFS ZIP snapshots (Local Bus, Light Rail, Metro Subway, MARC).
- Generated canonical vertex and edge CSVs, adjacency-list JSON, adjacency-matrix CSV, source manifest, and build summary.
- Implemented BFS, DFS, priority-queue Dijkstra, constrained Dijkstra, bridge/articulation detection, exhaustive small-graph oracle, and component counting.
- Generated four real mode-specific OD investigations with independently recomputed route totals.
- Generated a constrained-route experiment, three waiting-time scenarios, three global travel-time scenarios, five network interventions, and three edge-disruption magnitudes.
- Added eight hand-checked edge cases, 25 seeded random shortest-path graphs, 25 seeded cut-verification graphs, and three seeded metamorphic properties.
- Generated a seven-page technical report plus references page.
- Built the interactive Streamlit application and setup instructions.
- Latest automated test result: 11 passed.

## Still requires the student's own action
- Verify or add the original GTFS ZIP download date if recoverable; it is not encoded in the files.
- Independently review, understand, and if required rewrite algorithm implementations and proofs. The assignment explicitly requires independent student implementation and reasoning; AI assistance is documented.
- Confirm solo Canvas group/repository procedure with the instructor.
- Complete and sign the contribution statement truthfully.
- Record and include the student's own narrated MP4 walkthrough; no synthetic narration is supplied.
- Upload the final ZIP to Canvas and maintain the assigned private GitHub repository.

## Key scope limitation
The graph preserves feed-qualified stop IDs and deliberately does not infer cross-feed transfers. It is a union of four disconnected mode-specific scheduled networks, not a complete intermodal journey planner. This is documented in the report and data manifest.
- Application runtime smoke test remains a student-side check: Streamlit was not installed in the authoring environment and package installation was unavailable because network name resolution failed. The app source compiles; install `requirements.txt` locally and run the demonstration before submission.
