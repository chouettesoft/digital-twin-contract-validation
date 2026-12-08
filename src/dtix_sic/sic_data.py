"""Extract SIC inputs from the mapped BPOC instance graph.

SIC evaluates the same mapped semantic instance that is checked by SHACL.
This avoids independently reconstructing contract values from producer JSON.
"""

from rdflib import RDF

from .bpoc import QUDT
from .context import EX


def rul_sic_data_from_graph(graph):
    """Return the computed-RUL SIC data represented by a BPOC graph."""
    item = next(graph.subjects(RDF.type, EX.InformationItem), None)
    if item is None:
        return _empty_rul_data()

    asset = _first(graph.objects(item, EX.aboutAsset))
    quantity = _first(graph.objects(item, EX.hasValue))
    unit_node = _first(graph.objects(quantity, EX.unit)) if quantity is not None else None
    provenance = _first(graph.objects(item, EX.hasProvenance))

    unit = "hours" if unit_node == QUDT.HR else _string(unit_node)
    return {
        "asset_id": _string(_first(graph.objects(asset, EX.assetIdentifier))) if asset is not None else None,
        "information_type": _string(_first(graph.objects(item, EX.informationType))),
        "rul_hours": _number(_first(graph.objects(quantity, EX.numericValue))) if quantity is not None else None,
        "unit": unit,
        "confidence": _number(_first(graph.objects(item, EX.confidence))),
        "model_id": _string(_first(graph.objects(item, EX.modelIdentifier))),
        "model_version": _string(_first(graph.objects(item, EX.modelVersion))),
        "latency_ms": _number(_first(graph.objects(item, EX.latencyMilliseconds))),
        "provenance_id": _string(_first(graph.objects(provenance, EX.provenanceIdentifier))) if provenance is not None else None,
    }


def energy_sic_data_from_graph(graph):
    """Return the acquired-Energy SIC data represented by a BPOC graph."""
    item = next(graph.subjects(RDF.type, EX.InformationItem), None)
    if item is None:
        return _empty_energy_data()

    asset = _first(graph.objects(item, EX.aboutAsset))
    quantity = _first(graph.objects(item, EX.hasValue))
    unit_node = _first(graph.objects(quantity, EX.unit)) if quantity is not None else None
    provenance = _first(graph.objects(item, EX.hasProvenance))
    temporal = _first(graph.objects(item, EX.hasTemporalContext))

    unit = "KiloW-HR" if unit_node == QUDT["KiloW-HR"] else _string(unit_node)
    return {
        "asset_id": _string(_first(graph.objects(asset, EX.assetIdentifier))) if asset is not None else None,
        "information_type": _string(_first(graph.objects(item, EX.informationType))),
        "energy_kwh": _number(_first(graph.objects(quantity, EX.numericValue))) if quantity is not None else None,
        "unit": unit,
        "meter_id": _string(_first(graph.objects(provenance, EX.provenanceIdentifier))) if provenance is not None else None,
        "timestamp": _string(_first(graph.objects(temporal, EX.timestamp))) if temporal is not None else None,
    }


def _empty_rul_data():
    return {"asset_id": None, "information_type": None, "rul_hours": None, "unit": None,
            "confidence": None, "model_id": None, "model_version": None, "latency_ms": None}


def _empty_energy_data():
    return {"asset_id": None, "information_type": None, "energy_kwh": None, "unit": None,
            "meter_id": None, "timestamp": None}


def _first(values):
    return next(iter(values), None)


def _string(value):
    return None if value is None else str(value)


def _number(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
