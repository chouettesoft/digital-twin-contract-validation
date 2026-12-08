"""Wind-gearbox producer mapping to the journal BPOC representation."""

import json
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

from ..bpoc import QUDT
from ..context import EX


INSTANCE = Namespace("https://example.org/dtix/journal/instance/")
_HOUR_FACTORS = {"hours": Decimal("1"), "days": Decimal("24")}


class InvalidRulValueError(ValueError):
    """Invalid RUL numeric input with a stable SIC rejection condition."""

    def __init__(self, condition, message):
        super().__init__(message)
        self.condition = condition


def build_wind_gearbox_graph(payload):
    """Map one explicit wind-gearbox payload into a single BPOC graph.

    Expected keys: asset.id, optional asset.parent.id, prediction.rul
    (value and unit), model, source (systemId and optional context), and
    temporal (observedAt and generatedAt). Missing metadata is left absent
    for the SIC profiles to reject; a missing/unsupported unit is a mapping
    error because normalization would otherwise be ambiguous.
    """
    asset_data = _mapping(payload, "asset")
    component_id = _required_string(asset_data, "id")
    prediction = _mapping(payload, "prediction")
    rul = _mapping(prediction, "rul")
    source_value = rul.get("value")
    unit = rul.get("unit")
    if not isinstance(unit, str) or unit not in _HOUR_FACTORS:
        raise ValueError("RUL unit must be explicitly 'hours' or 'days'.")
    try:
        original_value = Decimal(str(source_value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise InvalidRulValueError("rul_value_invalid", "RUL value must be numeric.") from exc
    if not original_value.is_finite():
        raise InvalidRulValueError("rul_value_non_finite", "RUL value must be finite.")
    rul_hours = original_value * _HOUR_FACTORS[unit]

    graph = Graph()
    asset = _instance("asset", component_id)
    item = _instance("rul-item", component_id)
    quantity = _instance("rul-quantity", component_id)
    graph.add((asset, RDF.type, EX.Asset))
    graph.add((asset, EX.assetIdentifier, Literal(component_id)))
    graph.add((item, RDF.type, EX.InformationItem))
    graph.add((item, EX.aboutAsset, asset))
    graph.add((item, EX.informationConcept, EX.RemainingUsefulLife))
    graph.add((item, EX.informationType, Literal("computed")))
    graph.add((item, EX.hasValue, quantity))
    graph.add((quantity, RDF.type, EX.QuantityValue))
    graph.add((quantity, EX.numericValue, Literal(rul_hours, datatype=XSD.decimal)))
    graph.add((quantity, EX.unit, QUDT.HR))
    graph.add((quantity, EX.originalRulValue, Literal(original_value, datatype=XSD.decimal)))
    graph.add((quantity, EX.originalRulUnit, Literal(unit)))

    parent_data = asset_data.get("parent")
    if parent_data is not None:
        parent_id = _required_string(_as_mapping(parent_data, "asset.parent"), "id")
        parent = _instance("asset", parent_id)
        graph.add((parent, RDF.type, EX.Asset))
        graph.add((parent, EX.assetIdentifier, Literal(parent_id)))
        graph.add((asset, EX.partOfAsset, parent))

    if "confidence" in prediction and prediction["confidence"] is not None:
        graph.add((item, EX.confidence, _numeric_or_text(prediction["confidence"])))

    model = payload.get("model")
    if model is not None:
        model = _as_mapping(model, "model")
        _add_if_present(graph, item, EX.modelIdentifier, model.get("id"))
        _add_if_present(graph, item, EX.modelVersion, model.get("version"))

    source = payload.get("source")
    if source is not None:
        source = _as_mapping(source, "source")
        source_id = source.get("systemId")
        provenance = _instance("provenance", component_id)
        graph.add((item, EX.hasProvenance, provenance))
        graph.add((provenance, RDF.type, EX.Provenance))
        if isinstance(source_id, str):
            _add_if_present(graph, provenance, EX.provenanceIdentifier, source_id)
        if "context" in source and source["context"] is not None:
            context_json = json.dumps(source["context"], sort_keys=True, separators=(",", ":"))
            graph.add((item, EX.sourceContextJson, Literal(context_json)))

    temporal = payload.get("temporal")
    if temporal is not None:
        temporal = _as_mapping(temporal, "temporal")
        for role in ("observedAt", "generatedAt"):
            timestamp = temporal.get(role)
            if timestamp is not None:
                context_node = _instance("temporal", f"{component_id}-{role}")
                graph.add((item, EX.hasTemporalContext, context_node))
                graph.add((context_node, RDF.type, EX.TemporalContext))
                graph.add((context_node, EX.temporalRole, Literal(role)))
                graph.add((context_node, EX.timestamp, Literal(str(timestamp))))

    return graph


def _instance(kind, identifier):
    return URIRef(f"{INSTANCE}{kind}/{quote(str(identifier), safe='')}")


def _mapping(data, key):
    return _as_mapping(data.get(key), key)


def _as_mapping(value, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object.")
    return value


def _required_string(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string.")
    return value


def _numeric_or_text(value):
    try:
        numeric = Decimal(str(value))
        if numeric.is_finite():
            return Literal(numeric, datatype=XSD.decimal)
    except (InvalidOperation, ValueError, TypeError):
        pass
    return Literal(str(value))


def _add_if_present(graph, subject, predicate, value):
    if value is not None:
        graph.add((subject, predicate, Literal(str(value))))