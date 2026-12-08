"""Same-graph evaluation pipeline for independent journal SIC profiles."""

from .data import extract_sic_data
from .consumers import map_maintenance_target, map_operations_target
from .model import InvalidRulValueError, build_wind_gearbox_graph
from .profiles import MAINTENANCE_SIC, OPERATIONS_SIC, evaluate_profile
from .shacl import validate_graph


def run_wind_gearbox_exchange(payload, evaluation_time, report_path=None):
    """Build once, validate once, extract once, then evaluate both profiles."""
    try:
        graph = build_wind_gearbox_graph(payload)
    except InvalidRulValueError as exc:
        return {
            "graph": None,
            "mapping": {"accepted": False, "failed_conditions": (exc.condition,), "error": str(exc)},
            "shacl": None,
            "sic_data": None,
            "maintenance": _mapping_rejection(MAINTENANCE_SIC, exc),
            "operations": _mapping_rejection(OPERATIONS_SIC, exc),
        }
    shacl = validate_graph(graph, report_path)
    component_id = payload["asset"]["id"]
    if not shacl["conforms"]:
        return {
            "graph": graph,
            "shacl": shacl,
            "sic_data": None,
            "maintenance": _blocked_result(MAINTENANCE_SIC),
            "operations": _blocked_result(OPERATIONS_SIC),
        }

    sic_data = extract_sic_data(graph, component_id)
    maintenance = evaluate_profile(sic_data, MAINTENANCE_SIC, evaluation_time)
    operations = evaluate_profile(sic_data, OPERATIONS_SIC, evaluation_time)
    maintenance_payload = map_maintenance_target(sic_data) if maintenance["accepted"] else None
    operations_payload = map_operations_target(sic_data) if operations["accepted"] else None
    return {
        "graph": graph,
        "shacl": shacl,
        "sic_data": sic_data,
        "maintenance": {**maintenance, "consumer_payload": maintenance_payload},
        "operations": {**operations, "consumer_payload": operations_payload},
    }


def _blocked_result(profile):
    return {
        "profile_id": profile["id"],
        "profile_version": profile["version"],
        "accepted": False,
        "failed_conditions": ("shacl_nonconformance",),
        "details": {"shacl_conforms": False},
        "consumer_payload": None,
    }


def _mapping_rejection(profile, error):
    return {
        "profile_id": profile["id"],
        "profile_version": profile["version"],
        "accepted": False,
        "failed_conditions": (error.condition,),
        "details": {"mapping_error": str(error)},
        "consumer_payload": None,
    }