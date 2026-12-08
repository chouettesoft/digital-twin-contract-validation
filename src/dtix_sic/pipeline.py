"""Bounded DTIX-A exchange pipeline."""

from .mapping import map_energy, map_rul_target, map_rul_twin_a, map_rul_twin_c
from .profiles import ENERGY_PROFILE, RUL_PROFILE, evaluate_profile
from .shacl import validate_shacl
from .sic_data import energy_sic_data_from_graph, rul_sic_data_from_graph


def run_rul_exchange(payload, source="twin_a", report_path=None):
    if source == "twin_a":
        mapper = map_rul_twin_a
    elif source == "twin_c":
        mapper = map_rul_twin_c
    else:
        raise ValueError(f"Unsupported RUL source: {source!r}")
    graph = mapper(payload)
    shacl = validate_shacl(graph, "rul", report_path)
    sic = evaluate_profile(rul_sic_data_from_graph(graph), RUL_PROFILE)
    accepted = shacl["conforms"] and sic["valid"]
    return {"accepted": accepted, "graph": graph, "shacl": shacl, "sic": sic, "target": map_rul_target(graph) if accepted else None}


def run_energy_exchange(payload, report_path=None):
    graph = map_energy(payload)
    shacl = validate_shacl(graph, "energy", report_path)
    sic = evaluate_profile(energy_sic_data_from_graph(graph), ENERGY_PROFILE)
    return {"accepted": shacl["conforms"] and sic["valid"], "graph": graph, "shacl": shacl, "sic": sic}
