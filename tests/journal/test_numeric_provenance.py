from copy import deepcopy

import pytest
from rdflib import RDF

from dtix_sic.context import EX
from dtix_sic.journal.data import extract_sic_data
from dtix_sic.journal.model import build_wind_gearbox_graph
from dtix_sic.journal.pipeline import run_wind_gearbox_exchange
from dtix_sic.journal.profiles import MAINTENANCE_SIC, OPERATIONS_SIC, evaluate_profile
from dtix_sic.journal.shacl import validate_graph


EVALUATION_TIME = "2026-12-01T10:00:00Z"


def valid_payload():
    return {
        "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
        "prediction": {"rul": {"value": 240, "unit": "hours"}, "confidence": 0.95},
        "model": {"id": "gearbox-rul", "version": "3.2"},
        "source": {"systemId": "SCADA-7"},
        "temporal": {"observedAt": "2026-12-01T08:00:00Z", "generatedAt": "2026-12-01T09:00:00Z"},
    }


@pytest.mark.parametrize("confidence", [float("nan"), float("inf"), float("-inf"), "NaN", "not-numeric", None])
def test_invalid_confidence_is_rejected_without_consumer_payload(confidence):
    payload = valid_payload()
    payload["prediction"]["confidence"] = confidence

    result = run_wind_gearbox_exchange(payload, EVALUATION_TIME)

    assert result["shacl"]["conforms"] is True
    for name in ("maintenance", "operations"):
        assert result[name]["accepted"] is False
        assert "confidence_invalid" in result[name]["failed_conditions"]
        assert result[name]["consumer_payload"] is None


@pytest.mark.parametrize("rul_value", [float("nan"), float("inf"), float("-inf"), "not-numeric", None])
def test_invalid_rul_mapping_returns_rejection_conditions_without_targets(rul_value):
    payload = valid_payload()
    payload["prediction"]["rul"]["value"] = rul_value

    result = run_wind_gearbox_exchange(payload, EVALUATION_TIME)

    assert result["graph"] is None
    assert result["shacl"] is None
    assert result["sic_data"] is None
    assert result["mapping"]["accepted"] is False
    assert result["mapping"]["failed_conditions"] in {
        ("rul_value_invalid",),
        ("rul_value_non_finite",),
    }
    for name in ("maintenance", "operations"):
        assert result[name]["accepted"] is False
        assert result[name]["failed_conditions"] == result["mapping"]["failed_conditions"]
        assert result[name]["consumer_payload"] is None


@pytest.mark.parametrize("rul_value", [float("nan"), float("inf"), float("-inf"), "bad", None])
def test_profile_rejects_invalid_graph_derived_rul_values(rul_value):
    graph = build_wind_gearbox_graph(valid_payload())
    data = extract_sic_data(graph, "GBX-017")
    data["rul_hours"] = rul_value

    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(data, profile, EVALUATION_TIME)
        assert result["accepted"] is False
        assert "rul_value_invalid" in result["failed_conditions"]


def test_structural_provenance_without_identifier_passes_shacl_but_fails_sic():
    graph = build_wind_gearbox_graph(valid_payload())
    provenance = next(graph.subjects(RDF.type, EX.Provenance))
    graph.remove((provenance, EX.provenanceIdentifier, None))

    assert validate_graph(graph)["conforms"] is True
    data = extract_sic_data(graph, "GBX-017")
    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(data, profile, EVALUATION_TIME)
        assert result["accepted"] is False
        assert "provenance_required" in result["failed_conditions"]


def test_pipeline_reports_missing_provenance_identifier_as_sic_rejection():
    payload = valid_payload()
    payload["source"] = {}

    result = run_wind_gearbox_exchange(payload, EVALUATION_TIME)

    assert result["shacl"]["conforms"] is True
    assert "provenance_required" in result["maintenance"]["failed_conditions"]
    assert "provenance_required" in result["operations"]["failed_conditions"]
    assert result["maintenance"]["consumer_payload"] is None
    assert result["operations"]["consumer_payload"] is None


@pytest.mark.parametrize("source_id", [None, "   ", 123])
def test_missing_or_invalid_source_identifier_fails_sic(source_id):
    payload = valid_payload()
    payload["source"]["systemId"] = source_id

    result = run_wind_gearbox_exchange(payload, EVALUATION_TIME)

    assert result["shacl"]["conforms"] is True
    assert "provenance_required" in result["maintenance"]["failed_conditions"]
    assert "provenance_required" in result["operations"]["failed_conditions"]


def test_valid_source_identifier_passes_shacl_and_sic():
    result = run_wind_gearbox_exchange(valid_payload(), EVALUATION_TIME)

    assert result["shacl"]["conforms"] is True
    assert result["sic_data"]["provenance_id"] == "SCADA-7"
    assert result["maintenance"]["accepted"] is True
    assert result["operations"]["accepted"] is True


@pytest.mark.parametrize("invalid_structure", ["missing_link", "wrong_type"])
def test_missing_or_structurally_invalid_provenance_fails_shacl(invalid_structure):
    graph = build_wind_gearbox_graph(valid_payload())
    item = next(graph.subjects(RDF.type, EX.InformationItem))
    provenance = next(graph.objects(item, EX.hasProvenance))
    if invalid_structure == "missing_link":
        graph.remove((item, EX.hasProvenance, provenance))
    else:
        graph.remove((provenance, RDF.type, EX.Provenance))
        graph.add((provenance, RDF.type, EX.Asset))

    assert validate_graph(graph)["conforms"] is False