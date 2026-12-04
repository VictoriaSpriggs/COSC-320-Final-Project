# Processed data outputs

Generated from the four raw GTFS snapshots with:

```bash
python -m src.build_dataset --date 2026-12-03
python -m src.experiments
```

- `vertices.csv`: one feed-qualified stop vertex per participating GTFS stop
- `edges.csv`: route-specific directed consecutive-stop service records and median scheduled segment times
- `adjacency_list.json`: all directed service records, retaining route and mode distinctions
- `adjacency_matrix_min_minutes.csv`: minimum scheduled edge weight for each ordered endpoint pair; `INF` means no observed arc
- `source_manifest.json`: official feed URLs, SHA-256 hashes, file sizes, acquisition caveat
- `build_summary.json`: counts, density, storage, service-date filtering, and limitations
- `analysis_results.json`: route, constrained-routing, reachability, resilience, and sensitivity results

These are scheduled-data model outputs, not real-time travel predictions.
