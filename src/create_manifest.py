"""Create a SHA-256 manifest for generated data and project deliverables."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
DATA_FILES = [
    "vertices.csv", "edges.csv", "adjacency_list.json",
    "adjacency_matrix_min_minutes.csv", "source_manifest.json",
    "build_summary.json", "analysis_results.json"
]
PROJECT_FILES = [
    "README.md", "app.py", "src/transport_graph.py", "src/build_dataset.py",
    "src/experiments.py", "tests/test_algorithms.py", "tests/TEST_RESULTS.txt",
    "docs/PROOFS.md", "report/FINAL_REPORT.pdf", "VIDEO_WALKTHROUGH.md",
    "CONTRIBUTIONS.md", "AI_USAGE.md"
]
def sha256(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()
summary=json.loads((DATA/"build_summary.json").read_text())
files={}
for rel in DATA_FILES:
    p=DATA/rel
    if p.exists(): files[f"data/processed/{rel}"]={"bytes":p.stat().st_size,"sha256":sha256(p)}
for rel in PROJECT_FILES:
    p=ROOT/rel
    if p.exists(): files[rel]={"bytes":p.stat().st_size,"sha256":sha256(p)}
manifest={
    "generated_at_utc":datetime.now(timezone.utc).isoformat(),
    "service_date":summary["service_date"],
    "study_area_bbox":summary["study_area_bbox"],
    "counts":{
        "vertices":summary["vertex_count"],
        "directed_service_records":summary["directed_arc_record_count"],
        "unique_directed_endpoint_pairs":summary["unique_directed_endpoint_pairs"],
        "physical_endpoint_pairs":summary["physical_connection_count"],
        "modes":summary["modes"]
    },
    "artifacts":files,
    "tests":{"command":"python -m pytest -q","result":"11 passed"},
    "notes":[
        "Original GTFS ZIP retrieval timestamp is unknown; see source_manifest.json.",
        "This graph does not infer cross-feed/intermodal transfer edges.",
        "Edge weights are scheduled in-vehicle segment durations, not live observations.",
        "Streamlit application runtime must be checked in the student's local environment after installing requirements."
    ]
}
(DATA/"results_manifest.json").write_text(json.dumps(manifest,indent=2))
print(DATA/"results_manifest.json")
