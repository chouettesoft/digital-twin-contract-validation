"""Versioned SIC profile definitions and evaluation."""

from .logic import evaluate


RUL_PROFILE = {"id": "computed-rul", "version": "1.0", "rules": [
    ("asset_identifier_required", "asset identifier must exist", {"!!": [{"var": "asset_id"}]}),
    ("information_type_computed", "information type must be computed", {"==": [{"var": "information_type"}, "computed"]}),
    ("rul_hours_positive", "RUL must be positive and expressed in hours", {"and": [{">": [{"var": "rul_hours"}, 0]}, {"==": [{"var": "unit"}, "hours"]}]}),
    ("confidence_minimum", "confidence must be at least 0.80", {">=": [{"var": "confidence"}, 0.8]}),
    ("model_identifier_required", "model identifier must exist", {"!!": [{"var": "model_id"}]}),
    ("model_version_required", "model version must exist", {"!!": [{"var": "model_version"}]}),
    ("latency_limit", "producer-reported latency must not exceed 50 ms", {"<=": [{"var": "latency_ms"}, 50]}),
]}

ENERGY_PROFILE = {"id": "acquired-energy", "version": "1.1", "rules": [
    ("asset_identifier_required", "asset identifier must exist", {"!!": [{"var": "asset_id"}]}),
    ("information_type_acquired", "information type must be acquired", {"==": [{"var": "information_type"}, "acquired"]}),
    ("energy_non_negative", "energy value must be non-negative", {">=": [{"var": "energy_kwh"}, 0]}),
    ("energy_unit", "energy unit must be KiloW-HR", {"==": [{"var": "unit"}, "KiloW-HR"]}),
    ("meter_identifier_required", "meter identifier must exist", {"!!": [{"var": "meter_id"}]}),
    ("timestamp_required", "timestamp must exist", {"!!": [{"var": "timestamp"}]}),
    ("timestamp_timezone_lexical", "timestamp must contain an ISO-8601 timezone", {"match": [{"var": "timestamp"}, r"(?:Z|[+-][0-9]{2}:[0-9]{2})$"]}),
]}


def evaluate_profile(data, profile):
    errors = []
    for rule_id, message, expression in profile["rules"]:
        try:
            passed = bool(evaluate(expression, data))
        except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
            passed = False
            message = f"{message}: evaluation error: {exc}"
        if not passed:
            errors.append(f"{rule_id}: {message}")
    return {"valid": not errors, "errors": tuple(errors), "profile": profile["id"]}