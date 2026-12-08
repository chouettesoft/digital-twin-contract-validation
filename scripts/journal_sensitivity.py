"""Run the journal SIC confidence-threshold sensitivity experiment."""

import json
from copy import deepcopy
from pathlib import Path

from dtix_sic.journal.data import extract_sic_data
from dtix_sic.journal.model import build_wind_gearbox_graph
from dtix_sic.journal.profiles import MAINTENANCE_SIC, OPERATIONS_SIC, evaluate_profile


ROOT = Path(__file__).parents[1]
OUTPUT = ROOT / "journal_artifacts" / "sensitivity" / "confidence_thresholds.json"
EVALUATION_TIME = "2026-12-01T10:00:00Z"
CONFIDENCE_VALUES = (0.70, 0.75, 0.80, 0.85, 0.90, 0.95)
THRESHOLDS = CONFIDENCE_VALUES
PAYLOAD = {
    "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
    "prediction": {"rul": {"value": 10, "unit": "days"}, "confidence": 0.85},
    "model": {"id": "gearbox-rul", "version": "3.2"},
    "source": {"systemId": "SCADA-7", "context": {"bearingTempC": 78.4, "loadPercent": 62}},
    "temporal": {"observedAt": "2026-12-01T08:00:00Z", "generatedAt": "2026-12-01T09:00:00Z"},
}


def main():
    baseline_profiles = (MAINTENANCE_SIC, OPERATIONS_SIC)
    results = []
    threshold_sweeps = {}
    confidence_matrix = []
    for confidence in CONFIDENCE_VALUES:
        payload = deepcopy(PAYLOAD)
        payload["prediction"]["confidence"] = confidence
        graph = build_wind_gearbox_graph(payload)
        original_triples = frozenset(graph)
        original_triple_count = len(graph)
        data = extract_sic_data(graph, "GBX-017")
        original_data = deepcopy(data)
        profile_results = {}
        for profile in baseline_profiles:
            evaluation = evaluate_profile(data, profile, EVALUATION_TIME)
            profile_results[profile["id"]] = {
                "profile_version": profile["version"],
                "confidence_threshold": profile["confidence_threshold"],
                "outcome": "accepted" if evaluation["accepted"] else "rejected",
                "failed_conditions": evaluation["failed_conditions"],
            }
        graph_after = frozenset(graph)
        if graph_after != original_triples or data != original_data:
            raise RuntimeError("Confidence analysis mutated the BPOC graph or SIC data.")
        confidence_matrix.append({
            "confidence": confidence,
            "graph_triples_before": original_triple_count,
            "graph_triples_after": len(graph),
            "graph_unchanged": True,
            "sic_data_unchanged": True,
            "profiles": profile_results,
        })

    for baseline in baseline_profiles:
        payload = deepcopy(PAYLOAD)
        payload["prediction"]["confidence"] = 0.85
        graph = build_wind_gearbox_graph(payload)
        original_triples = frozenset(graph)
        original_data = extract_sic_data(graph, "GBX-017")
        profile_sweep = []
        for threshold in THRESHOLDS:
            profile = deepcopy(baseline)
            profile["confidence_threshold"] = threshold
            data = deepcopy(original_data)
            data_before_evaluation = deepcopy(data)
            evaluation = evaluate_profile(data, profile, EVALUATION_TIME)
            if data != data_before_evaluation:
                raise RuntimeError("Threshold evaluation mutated graph-derived SIC data.")
            profile_sweep.append({
                "profile_id": profile["id"],
                "profile_version": profile["version"],
                "confidence_threshold": threshold,
                "outcome": "accepted" if evaluation["accepted"] else "rejected",
                "failed_conditions": evaluation["failed_conditions"],
            })
            results.append(profile_sweep[-1])
        if frozenset(graph) != original_triples or original_data != extract_sic_data(graph, "GBX-017"):
            raise RuntimeError("Threshold analysis mutated the BPOC graph or SIC data.")
        threshold_sweeps[baseline["id"]] = {
            "payload_confidence": 0.85,
            "graph_triples_before": len(original_triples),
            "graph_triples_after": len(graph),
            "graph_unchanged": True,
            "sic_data_unchanged": True,
            "results": profile_sweep,
        }

    result = {
        "evaluation_time": EVALUATION_TIME,
        "confidence_values": CONFIDENCE_VALUES,
        "confidence_matrix": confidence_matrix,
        "threshold_sweeps": threshold_sweeps,
        "results": results,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()