from pathlib import Path

from rdflib import Literal
from rdflib.namespace import XSD

from dtix_sic.bpoc import build_energy_graph, build_rul_graph
from dtix_sic.context import EX
from dtix_sic.shacl import validate_shacl


REPORTS = Path(__file__).parents[1] / "reports" / "shacl"


def _rul_graph():
    return build_rul_graph("MACHINE-101", 240, 0.95, "RUL-Predictor", "2.1", "2026-11-01T10:00:00Z", 12)


def _energy_graph():
    return build_energy_graph("MACHINE-101", 12.5, "METER-1", "2026-11-01T10:00:00Z")


def _report(graph, profile, name):
    return validate_shacl(graph, profile, REPORTS / f"{name}.ttl")


def test_valid_rul_graph_conforms():
    result = _report(_rul_graph(), "rul", "valid_rul")
    assert result["conforms"] is True


def test_rul_missing_unit_fails_unit_constraint():
    graph = _rul_graph()
    quantity = next(graph.subjects(EX.numericValue, Literal("240", datatype=XSD.decimal)))
    graph.remove((quantity, EX.unit, None))
    result = _report(graph, "rul", "rul_missing_unit")
    assert result["conforms"] is False
    assert "RUL unit must be explicitly hours" in result["text"]


def test_rul_incorrect_concept_fails_concept_constraint():
    graph = _rul_graph()
    item = next(graph.subjects(EX.informationConcept, EX.RemainingUsefulLife))
    graph.set((item, EX.informationConcept, EX.EnergyConsumption))
    result = _report(graph, "rul", "rul_incorrect_concept")
    assert result["conforms"] is False
    assert "RUL information concept is required" in result["text"]


def test_valid_energy_graph_conforms():
    result = _report(_energy_graph(), "energy", "valid_energy")
    assert result["conforms"] is True


def test_energy_incorrect_unit_fails_unit_constraint():
    graph = _energy_graph()
    quantity = next(graph.subjects(EX.numericValue, Literal("12.5", datatype=XSD.decimal)))
    graph.set((quantity, EX.unit, EX.Hour))
    result = _report(graph, "energy", "energy_incorrect_unit")
    assert result["conforms"] is False
    assert "Energy unit must be QUDT KiloW-HR" in result["text"]


def test_energy_negative_value_fails_non_negative_constraint():
    graph = _energy_graph()
    quantity = next(graph.subjects(EX.numericValue, Literal("12.5", datatype=XSD.decimal)))
    graph.set((quantity, EX.numericValue, Literal("-1", datatype=XSD.decimal)))
    result = _report(graph, "energy", "energy_negative_value")
    assert result["conforms"] is False
    assert "Energy value must be non-negative" in result["text"]