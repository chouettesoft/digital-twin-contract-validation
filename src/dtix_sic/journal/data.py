"""Deterministic SIC-data extraction from a journal BPOC graph."""

import json

from rdflib import RDF

from ..bpoc import QUDT
from ..context import EX


def extract_sic_data(graph, component_id):
    """Extract one explicitly identified gearbox RUL item, rejecting ambiguity."""
    assets = [asset for asset in graph.subjects(RDF.type, EX.Asset)
              if any(str(value) == component_id for value in graph.objects(asset, EX.assetIdentifier))]
    if len(assets) != 1:
        raise ValueError(f"Expected exactly one Asset identified by {component_id!r}; found {len(assets)}.")
    asset = assets[0]
    items = [item for item in graph.subjects(RDF.type, EX.InformationItem)
             if (item, EX.aboutAsset, asset) in graph
             and (item, EX.informationConcept, EX.RemainingUsefulLife) in graph]
    if len(items) != 1:
        raise ValueError(f"Expected exactly one RUL InformationItem for {component_id!r}; found {len(items)}.")
    item = items[0]

    quantity = _unique(graph.objects(item, EX.hasValue))
    provenance = _unique(graph.objects(item, EX.hasProvenance))
    parent = _unique(graph.objects(asset, EX.partOfAsset))
    time_values = {"observedAt": [], "generatedAt": []}
    for temporal in graph.objects(item, EX.hasTemporalContext):
        role = _unique(graph.objects(temporal, EX.temporalRole))
        timestamp = _unique(graph.objects(temporal, EX.timestamp))
        if role is not None and str(role) in time_values:
            time_values[str(role)].append(None if timestamp is None else str(timestamp))

    context_literal = _unique(graph.objects(item, EX.sourceContextJson))
    try:
        source_context = json.loads(str(context_literal)) if context_literal is not None else None
    except (TypeError, ValueError):
        source_context = None

    unit_node = _unique(graph.objects(quantity, EX.unit)) if quantity is not None else None
    numeric_value = _unique(graph.objects(quantity, EX.numericValue)) if quantity is not None else None
    return {
        "component_id": component_id,
        "parent_turbine_id": _string(_unique(graph.objects(parent, EX.assetIdentifier))) if parent is not None else None,
        "information_type": _string(_unique(graph.objects(item, EX.informationType))),
        "rul_hours": _number(numeric_value),
        "unit": "hours" if unit_node == QUDT.HR else _string(unit_node),
        "original_rul_value": _number(_unique(graph.objects(quantity, EX.originalRulValue))) if quantity is not None else None,
        "original_rul_unit": _string(_unique(graph.objects(quantity, EX.originalRulUnit))) if quantity is not None else None,
        "confidence": _number(_unique(graph.objects(item, EX.confidence))),
        "model_identifier": _string(_unique(graph.objects(item, EX.modelIdentifier))),
        "model_version": _string(_unique(graph.objects(item, EX.modelVersion))),
        "provenance_id": _string(_unique(graph.objects(provenance, EX.provenanceIdentifier))) if provenance is not None else None,
        "source_context": source_context,
        "observed_at": _one_or_none(time_values["observedAt"]),
        "generated_at": _one_or_none(time_values["generatedAt"]),
    }


def _unique(values):
    values = list(values)
    return values[0] if len(values) == 1 else None


def _one_or_none(values):
    return values[0] if len(values) == 1 else None


def _string(value):
    return None if value is None else str(value)


def _number(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None