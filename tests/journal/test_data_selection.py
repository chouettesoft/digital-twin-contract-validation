import pytest
from rdflib import Literal, RDF, URIRef

from dtix_sic.context import EX
from dtix_sic.journal.data import extract_sic_data
from dtix_sic.journal.model import build_wind_gearbox_graph


def test_graph_extraction_requires_exact_component_and_item_identity():
    graph = build_wind_gearbox_graph({
        "asset": {"id": "GBX-017"},
        "prediction": {"rul": {"value": 10, "unit": "hours"}},
    })
    item = next(graph.subjects(RDF.type, EX.InformationItem))
    graph.add((item, EX.confidence, Literal("0.9")))
    second_item = URIRef(f"{item}-ambiguous")
    graph.add((second_item, RDF.type, EX.InformationItem))
    graph.add((second_item, EX.aboutAsset, next(graph.subjects(EX.assetIdentifier, Literal("GBX-017")))))
    graph.add((second_item, EX.informationConcept, EX.RemainingUsefulLife))

    with pytest.raises(ValueError, match="exactly one RUL InformationItem"):
        extract_sic_data(graph, "GBX-017")


def test_unknown_component_is_not_replaced_by_first_graph_asset():
    graph = build_wind_gearbox_graph({
        "asset": {"id": "GBX-017"},
        "prediction": {"rul": {"value": 10, "unit": "hours"}},
    })

    with pytest.raises(ValueError, match="Expected exactly one Asset"):
        extract_sic_data(graph, "GBX-999")