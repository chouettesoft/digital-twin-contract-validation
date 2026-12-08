from pathlib import Path

from rdflib import Graph, RDF
from rdflib.namespace import OWL, RDFS

from dtix_sic.context import EX


ROOT = Path(__file__).parents[1]
CORE = ROOT / "ontology" / "bpoc_core.ttl"
ENERGY = ROOT / "ontology" / "bpoc_energy_extension.ttl"


def test_core_does_not_declare_energy_consumption():
    graph = Graph().parse(CORE, format="turtle")

    assert (EX.EnergyConsumption, None, None) not in graph


def test_energy_extension_imports_core_and_declares_energy_consumption():
    graph = Graph().parse(ENERGY, format="turtle")

    assert (EX.BPOCEnergyExtension, OWL.imports, EX.BPOCCore) in graph
    assert (EX.EnergyConsumption, RDF.type, EX.InformationConcept) in graph


def test_core_classes_and_properties_retain_original_definitions():
    graph = Graph().parse(CORE, format="turtle")

    for class_name in ("Asset", "InformationItem", "InformationConcept", "QuantityValue", "Provenance", "TemporalContext"):
        assert (getattr(EX, class_name), RDF.type, OWL.Class) in graph
    assert (EX.assetIdentifier, RDF.type, OWL.DatatypeProperty) in graph
    assert (EX.assetIdentifier, RDFS.domain, EX.Asset) in graph
    assert (EX.informationConcept, RDF.type, OWL.ObjectProperty) in graph
    assert (EX.informationConcept, RDFS.domain, EX.InformationItem) in graph


def test_energy_extension_does_not_redefine_core_classes_or_properties():
    core = Graph().parse(CORE, format="turtle")
    extension = Graph().parse(ENERGY, format="turtle")
    definition_types = {OWL.Class, OWL.DatatypeProperty, OWL.ObjectProperty}
    core_definitions = {subject for subject, predicate, object_ in core if predicate == RDF.type and object_ in definition_types}
    extension_definitions = {subject for subject, predicate, object_ in extension if predicate == RDF.type and object_ in definition_types}

    assert core_definitions.isdisjoint(extension_definitions)