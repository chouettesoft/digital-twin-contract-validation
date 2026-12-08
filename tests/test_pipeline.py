import pytest
from rdflib import Graph, RDF
from rdflib import Namespace

from dtix_sic import map_rul_twin_c, run_energy_exchange, run_rul_exchange
from dtix_sic.context import EX

QUDT = Namespace("http://qudt.org/vocab/unit/")


RUL_A = {
    "assetId": "MACHINE-101",
    "remainingLifeHours": 240,
    "confidence": 0.95,
    "modelId": "RUL-Predictor",
    "modelVersion": "2.1",
    "generationTime": "2026-11-01T10:00:00Z",
    "latencyMs": 12,
}

RUL_C = {
    "asset": {"id": "MACHINE-101"},
    "health": {"remainingUsefulLife": {"value": 240, "unit": "hours", "confidence": 0.95}, "model": {"id": "RUL-Predictor", "version": "2.1"}},
    "observedAt": "2026-11-01T10:00:00Z",
    "latencyMs": 12,
}


def test_two_rul_representations_map_to_same_target():
    first = run_rul_exchange(RUL_A)
    second = run_rul_exchange(RUL_C, source="twin_c")
    assert first["accepted"] is True
    assert second["accepted"] is True
    assert first["target"] == second["target"] == {"assetId": "MACHINE-101", "estimatedServiceLifeDays": 10.0}


def test_twin_c_mapping_preserves_confidence_in_bpoc_graph():
    graph = map_rul_twin_c(RUL_C)
    item = next(graph.subjects(EX.informationConcept, EX.RemainingUsefulLife))
    quantity = next(graph.objects(item, EX.hasValue))

    assert float(next(graph.objects(item, EX.confidence))) == 0.95
    assert float(next(graph.objects(quantity, EX.numericValue))) == 240
    assert next(graph.objects(quantity, EX.unit)) == QUDT.HR


def test_twin_c_hours_is_accepted_and_sic_uses_normalized_hours():
    result = run_rul_exchange(RUL_C, source="twin_c")

    assert result["accepted"] is True
    assert result["shacl"]["conforms"] is True
    assert result["sic"]["valid"] is True
    assert result["sic"]["errors"] == ()


def test_twin_c_days_are_explicitly_converted_to_hours():
    payload = {**RUL_C, "health": {**RUL_C["health"], "remainingUsefulLife": {"value": 10, "unit": "days", "confidence": 0.95}}}
    result = run_rul_exchange(payload, source="twin_c")
    quantity = next(result["graph"].objects(None, EX.hasValue))

    assert result["accepted"] is True
    assert result["sic"]["valid"] is True
    assert float(next(result["graph"].objects(quantity, EX.numericValue))) == 240
    assert result["target"] == {"assetId": "MACHINE-101", "estimatedServiceLifeDays": 10.0}


@pytest.mark.parametrize("unit", [None, "minutes"])
def test_twin_c_missing_or_unsupported_unit_is_rejected(unit):
    prediction = {"value": 240, "confidence": 0.95}
    if unit is not None:
        prediction["unit"] = unit
    payload = {**RUL_C, "health": {**RUL_C["health"], "remainingUsefulLife": prediction}}

    with pytest.raises(ValueError, match="unit"):
        map_rul_twin_c(payload)


@pytest.mark.parametrize("source", ["twin_b", "", None])
def test_rul_exchange_rejects_invalid_source(source):
    with pytest.raises(ValueError, match="Unsupported RUL source"):
        run_rul_exchange(RUL_A, source=source)


def test_energy_pipeline_accepts_bounded_fixture():
    result = run_energy_exchange({"assetId": "MACHINE-101", "energyKwh": 12.5, "meterId": "METER-1", "timestamp": "2026-11-01T10:00:00Z"})
    assert result["accepted"] is True
    assert result["shacl"]["conforms"] is True
    assert result["sic"]["valid"] is True


def test_energy_pipeline_rejects_negative_value():
    result = run_energy_exchange({"assetId": "MACHINE-101", "energyKwh": -1, "meterId": "METER-1", "timestamp": "2026-11-01T10:00:00Z"})
    assert result["accepted"] is False
    assert result["sic"]["valid"] is False


@pytest.mark.parametrize(
    ("field", "value", "rule_id"),
    [
        ("confidence", 0.70, "confidence_minimum"),
        ("modelVersion", "", "model_version_required"),
        ("latencyMs", 60, "latency_limit"),
    ],
)
def test_shacl_conformant_rul_graph_can_be_rejected_by_sic(field, value, rule_id):
    payload = {**RUL_A, field: value}

    result = run_rul_exchange(payload)

    assert result["shacl"]["conforms"] is True
    assert result["sic"]["valid"] is False
    assert any(error.startswith(f"{rule_id}:") for error in result["sic"]["errors"])
    assert result["accepted"] is False
    assert result["target"] is None


def test_energy_sic_rejects_missing_meter_identifier_after_shacl_conforms():
    payload = {"assetId": "MACHINE-101", "energyKwh": 12.5, "meterId": "", "timestamp": "2026-11-01T10:00:00Z"}

    result = run_energy_exchange(payload)

    assert result["shacl"]["conforms"] is True
    assert result["sic"]["valid"] is False
    assert any(error.startswith("meter_identifier_required:") for error in result["sic"]["errors"])
    assert result["accepted"] is False


def test_energy_sic_rejects_timestamp_without_timezone_after_shacl_conforms():
    payload = {"assetId": "MACHINE-101", "energyKwh": 12.5, "meterId": "METER-1", "timestamp": "2026-11-01T10:00:00"}

    result = run_energy_exchange(payload)

    assert result["shacl"]["conforms"] is True
    assert result["sic"]["valid"] is False
    assert any(error.startswith("timestamp_timezone_lexical:") for error in result["sic"]["errors"])
    assert result["accepted"] is False