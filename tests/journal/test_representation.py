from rdflib import RDF

from dtix_sic.context import EX
from dtix_sic.journal.model import build_wind_gearbox_graph


def valid_payload(value=10, unit="days"):
    return {
        "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
        "prediction": {"rul": {"value": value, "unit": unit}, "confidence": 0.95},
        "model": {"id": "gearbox-rul", "version": "3.2"},
        "source": {"systemId": "SCADA-7", "context": {"bearingTempC": 78.4, "loadPercent": 62}},
        "temporal": {"observedAt": "2026-11-30T09:00:00Z", "generatedAt": "2026-11-30T09:15:00Z"},
    }


def test_component_identity_parent_and_normalized_rul_are_preserved():
    graph = build_wind_gearbox_graph(valid_payload())
    gearbox = next(asset for asset, identifier in graph.subject_objects(EX.assetIdentifier)
                   if str(identifier) == "GBX-017")
    parent = next(graph.objects(gearbox, EX.partOfAsset))
    quantity = next(graph.objects(None, EX.originalRulValue))

    assert str(next(graph.objects(gearbox, EX.assetIdentifier))) == "GBX-017"
    assert str(next(graph.objects(parent, EX.assetIdentifier))) == "WT-017"
    quantity_node = next(graph.subjects(EX.originalRulValue, quantity))
    assert float(next(graph.objects(quantity_node, EX.numericValue))) == 240
    assert str(next(graph.objects(quantity_node, EX.originalRulUnit))) == "days"


def test_producer_model_confidence_source_context_and_distinct_times_are_preserved():
    graph = build_wind_gearbox_graph(valid_payload(value=240, unit="hours"))
    item = next(graph.subjects(RDF.type, EX.InformationItem))
    provenance = next(graph.objects(item, EX.hasProvenance))
    temporal = {str(next(graph.objects(node, EX.temporalRole))): str(next(graph.objects(node, EX.timestamp)))
                for node in graph.objects(item, EX.hasTemporalContext)}

    assert str(next(graph.objects(item, EX.modelIdentifier))) == "gearbox-rul"
    assert str(next(graph.objects(item, EX.modelVersion))) == "3.2"
    assert float(next(graph.objects(item, EX.confidence))) == 0.95
    assert str(next(graph.objects(provenance, EX.provenanceIdentifier))) == "SCADA-7"
    assert '"bearingTempC":78.4' in str(next(graph.objects(item, EX.sourceContextJson)))
    assert temporal == {
        "observedAt": "2026-11-30T09:00:00Z",
        "generatedAt": "2026-11-30T09:15:00Z",
    }


def test_hours_input_is_preserved_without_conversion():
    graph = build_wind_gearbox_graph(valid_payload(value=240, unit="hours"))
    quantity = next(graph.subjects(EX.originalRulUnit, None))

    assert float(next(graph.objects(quantity, EX.numericValue))) == 240
    assert str(next(graph.objects(quantity, EX.originalRulUnit))) == "hours"


def test_journal_extension_preserves_exact_six_core_primitives():
    from pathlib import Path

    from rdflib import Graph, Namespace, RDF
    from rdflib.namespace import OWL

    root = Path(__file__).parents[2]
    ontology = Graph().parse(root / "ontology" / "bpoc_core.ttl", format="turtle")
    extension = Graph().parse(root / "ontology" / "dtix_journal_extension.ttl", format="turtle")
    dtix = Namespace("https://example.org/dtix#")
    primitive_classes = {dtix.Asset, dtix.InformationItem, dtix.InformationConcept,
                         dtix.QuantityValue, dtix.Provenance, dtix.TemporalContext}

    assert primitive_classes <= set(ontology.subjects(RDF.type, OWL.Class))
    assert set(extension.subjects(RDF.type, OWL.Class)) == set()
    assert (dtix.partOfAsset, RDF.type, OWL.ObjectProperty) in extension
    assert (dtix.partOfAsset, OWL.inverseOf, dtix.hasPart) not in extension


def test_missing_or_unsupported_unit_is_rejected():
    for unit in (None, "minutes"):
        payload = valid_payload()
        if unit is None:
            del payload["prediction"]["rul"]["unit"]
        else:
            payload["prediction"]["rul"]["unit"] = unit
        try:
            build_wind_gearbox_graph(payload)
        except ValueError as exc:
            assert "unit" in str(exc)
        else:
            raise AssertionError(f"unit {unit!r} should be rejected")