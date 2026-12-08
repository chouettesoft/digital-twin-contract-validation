"""Stage-separated single-process benchmark for the journal RUL exchange."""

import importlib.metadata
import json
import math
import platform
import statistics
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from dtix_sic.journal.consumers import map_maintenance_target
from dtix_sic.journal.data import extract_sic_data
from dtix_sic.journal.model import build_wind_gearbox_graph
from dtix_sic.journal.pipeline import run_wind_gearbox_exchange
from dtix_sic.journal.profiles import MAINTENANCE_SIC, OPERATIONS_SIC, evaluate_profile
from dtix_sic.journal.shacl import validate_graph


ROOT = Path(__file__).parents[1]
OUTPUT_DIR = ROOT / "journal_artifacts" / "benchmarks"
EXECUTION_TIME = datetime.now(timezone.utc)
OUTPUT = OUTPUT_DIR / f"journal_pipeline_{EXECUTION_TIME.strftime('%Y%m%dT%H%M%SZ')}.json"
WARMUP = 20
ITERATIONS = 500
EVALUATION_TIME = "2026-12-01T10:00:00Z"
PAYLOAD = {
    "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
    "prediction": {"rul": {"value": 10, "unit": "days"}, "confidence": 0.95},
    "model": {"id": "gearbox-rul", "version": "3.2"},
    "source": {"systemId": "SCADA-7", "context": {"bearingTempC": 78.4, "loadPercent": 62}},
    "temporal": {"observedAt": "2026-12-01T08:00:00Z", "generatedAt": "2026-12-01T09:00:00Z"},
}


def measure(name, function):
    for _ in range(WARMUP):
        function()
    samples = []
    for _ in range(ITERATIONS):
        start = time.perf_counter_ns()
        function()
        samples.append((time.perf_counter_ns() - start) / 1_000_000)
    ordered = sorted(samples)
    return {
        "stage": name,
        "warmup": WARMUP,
        "iterations": ITERATIONS,
        "mean_ms": statistics.mean(samples),
        "median_ms": statistics.median(samples),
        "stdev_ms": statistics.stdev(samples),
        "p95_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
    }


def main():
    graph = build_wind_gearbox_graph(PAYLOAD)
    shacl = validate_graph(graph)
    if not shacl["conforms"]:
        raise RuntimeError(shacl["text"])
    sic_data = extract_sic_data(graph, "GBX-017")
    maintenance_payload = map_maintenance_target(sic_data)
    profile_pair = (deepcopy(MAINTENANCE_SIC), deepcopy(OPERATIONS_SIC))

    stages = [
        measure("graph_construction", lambda: build_wind_gearbox_graph(PAYLOAD)),
        measure("shacl_validation", lambda: validate_graph(graph)),
        measure("sic_data_extraction", lambda: extract_sic_data(graph, "GBX-017")),
        measure("one_sic_evaluation", lambda: evaluate_profile(sic_data, MAINTENANCE_SIC, EVALUATION_TIME)),
        measure("two_sic_evaluations", lambda: tuple(
            evaluate_profile(sic_data, profile, EVALUATION_TIME) for profile in profile_pair
        )),
        measure("target_mapping", lambda: map_maintenance_target(sic_data)),
        measure("total_pipeline", lambda: run_wind_gearbox_exchange(PAYLOAD, EVALUATION_TIME)),
    ]
    result = {
        "execution_time_utc": EXECUTION_TIME.isoformat(),
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
            "dependencies": {
                name: importlib.metadata.version(name)
                for name in ("rdflib", "pyshacl", "pytest")
            },
        },
        "workload": {
            "scenario": "wind gearbox component RUL",
            "component_id": "GBX-017",
            "parent_turbine_id": "WT-017",
            "payload_bytes": len(json.dumps(PAYLOAD, separators=(",", ":")).encode("utf-8")),
            "graph_triples": len(graph),
            "profile_ids": [MAINTENANCE_SIC["id"], OPERATIONS_SIC["id"]],
            "network_latency_included": False,
        },
        "method": {
            "warmup_iterations": WARMUP,
            "measured_iterations": ITERATIONS,
            "percentiles": "P95 uses nearest-rank sorted sample index ceil(0.95*n)-1.",
            "stage_measurements_are_separate": True,
            "total_pipeline_is_measured_directly": True,
        },
        "stages": stages,
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()