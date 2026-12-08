"""Explicit mappings for the bounded local representations."""

from .bpoc import build_energy_graph, build_rul_graph


def map_rul_twin_a(payload):
    """Map the flat Twin A RUL representation into BPOC."""
    return build_rul_graph(
        payload["assetId"], payload["remainingLifeHours"], payload["confidence"],
        payload["modelId"], payload["modelVersion"], payload["generationTime"],
        payload.get("latencyMs", payload.get("latency_ms", 0)),
    )


def map_rul_twin_c(payload):
    """Map the nested Twin C RUL representation into the same BPOC graph."""
    asset = payload["asset"]["id"]
    prediction = payload["health"]["remainingUsefulLife"]
    model = payload["health"]["model"]
    rul_hours = _rul_hours(prediction)
    return build_rul_graph(
        asset, rul_hours, prediction["confidence"],
        model["id"], model["version"], payload["observedAt"], payload.get("latencyMs", 0),
    )


def map_energy(payload):
    """Map the bounded acquired Energy fixture into BPOC."""
    return build_energy_graph(payload["assetId"], payload["energyKwh"], payload["meterId"], payload["timestamp"])


def map_rul_target(graph):
    """Return the target representation in days after BPOC validation."""
    from .context import EX
    quantity = next(graph.objects(None, EX.hasValue))
    hours = float(next(graph.objects(quantity, EX.numericValue)))
    asset = next(graph.objects(None, EX.aboutAsset))
    asset_id = str(next(graph.objects(asset, EX.assetIdentifier)))
    return {"assetId": asset_id, "estimatedServiceLifeDays": hours / 24}


def _rul_hours(prediction):
    unit = prediction.get("unit")
    if unit == "hours":
        return prediction["value"]
    if unit == "days":
        return prediction["value"] * 24
    if unit is None:
        raise ValueError("Twin C RUL unit is required.")
    raise ValueError(f"Unsupported Twin C RUL unit: {unit!r}")