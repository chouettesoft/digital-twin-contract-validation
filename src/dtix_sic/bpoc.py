"""Deterministic BPOC graph construction for the bounded scenarios."""

from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

from .context import EX

QUDT = Namespace("http://qudt.org/vocab/unit/")


def build_rul_graph(asset_id, rul_hours, confidence, model_id, model_version,
                    generation_time, latency_ms):
    graph = Graph()
    asset = _uri("asset", asset_id)
    item = _uri("rul", asset_id)
    quantity = _uri("rul-value", asset_id)
    provenance = _uri("rul-provenance", asset_id)
    graph.add((asset, RDF.type, EX.Asset))
    graph.add((asset, EX.assetIdentifier, Literal(asset_id)))
    graph.add((item, RDF.type, EX.InformationItem))
    graph.add((item, EX.aboutAsset, asset))
    graph.add((item, EX.informationConcept, EX.RemainingUsefulLife))
    graph.add((item, EX.informationType, Literal("computed")))
    graph.add((item, EX.hasValue, quantity))
    graph.add((item, EX.confidence, Literal(confidence, datatype=XSD.decimal)))
    graph.add((item, EX.modelIdentifier, Literal(model_id)))
    graph.add((item, EX.modelVersion, Literal(model_version)))
    graph.add((item, EX.latencyMilliseconds, Literal(latency_ms, datatype=XSD.decimal)))
    graph.add((item, EX.generationTime, Literal(generation_time)))
    graph.add((quantity, RDF.type, EX.QuantityValue))
    graph.add((quantity, EX.numericValue, Literal(rul_hours, datatype=XSD.decimal)))
    graph.add((quantity, EX.unit, QUDT.HR))
    graph.add((item, EX.hasProvenance, provenance))
    graph.add((provenance, RDF.type, EX.Provenance))
    return graph


def build_energy_graph(asset_id, energy_kwh, meter_id, timestamp):
    graph = Graph()
    asset = _uri("asset", asset_id)
    item = _uri("energy", f"{asset_id}-{timestamp}")
    quantity = _uri("energy-value", f"{asset_id}-{timestamp}")
    provenance = _uri("energy-provenance", meter_id)
    temporal = _uri("energy-time", f"{asset_id}-{timestamp}")
    graph.add((asset, RDF.type, EX.Asset))
    graph.add((asset, EX.assetIdentifier, Literal(asset_id)))
    graph.add((item, RDF.type, EX.InformationItem))
    graph.add((item, EX.aboutAsset, asset))
    graph.add((item, EX.informationConcept, EX.EnergyConsumption))
    graph.add((item, EX.informationType, Literal("acquired")))
    graph.add((item, EX.hasValue, quantity))
    graph.add((item, EX.hasProvenance, provenance))
    graph.add((item, EX.hasTemporalContext, temporal))
    graph.add((quantity, RDF.type, EX.QuantityValue))
    graph.add((quantity, EX.numericValue, Literal(energy_kwh, datatype=XSD.decimal)))
    graph.add((quantity, EX.unit, QUDT["KiloW-HR"]))
    graph.add((provenance, RDF.type, EX.Provenance))
    graph.add((provenance, EX.provenanceIdentifier, Literal(meter_id)))
    graph.add((temporal, RDF.type, EX.TemporalContext))
    graph.add((temporal, EX.timestamp, Literal(timestamp)))
    return graph


def _uri(kind, value):
    safe = "".join(character if character.isalnum() else "-" for character in str(value))
    return URIRef(f"https://example.org/dtix/instance/{kind}/{safe}")