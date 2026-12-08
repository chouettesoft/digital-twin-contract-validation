"""Persist one journal demonstration run and its SHACL validation report."""

import json
from pathlib import Path

from dtix_sic.journal.pipeline import run_wind_gearbox_exchange


ROOT = Path(__file__).parents[1]
OUTPUT_DIR = ROOT / "journal_artifacts" / "profile-evaluations"
EVALUATION_TIME = "2026-12-01T10:00:00Z"
PAYLOAD = {
    "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
    "prediction": {"rul": {"value": 10, "unit": "days"}, "confidence": 0.85},
    "model": {"id": "gearbox-rul", "version": "3.2"},
    "source": {"systemId": "SCADA-7", "context": {"bearingTempC": 78.4, "loadPercent": 62}},
    "temporal": {"observedAt": "2026-12-01T08:00:00Z", "generatedAt": "2026-12-01T09:00:00Z"},
}


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result = run_wind_gearbox_exchange(
        PAYLOAD,
        EVALUATION_TIME,
        report_path=OUTPUT_DIR / "shacl-report.ttl",
    )
    report = {
        "evaluation_time": EVALUATION_TIME,
        "payload": PAYLOAD,
        "graph_triples": len(result["graph"]),
        "shacl_conforms": result["shacl"]["conforms"],
        "sic_data": result["sic_data"],
        "maintenance": result["maintenance"],
        "operations": result["operations"],
    }
    (OUTPUT_DIR / "profile-evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()