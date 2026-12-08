"""Versioned journal SIC profiles and configurable temporal policies."""

from datetime import datetime, timezone
import math


MAINTENANCE_SIC = {
    "id": "maintenance-rul",
    "version": "1.0.0",
    "purpose": "Maintenance planning consumer acceptance.",
    "confidence_threshold": 0.90,
    "freshness_hours": {"observed_at": 24, "generated_at": 24},
}

OPERATIONS_SIC = {
    "id": "operations-rul",
    "version": "1.0.0",
    "purpose": "Operations monitoring consumer acceptance.",
    "confidence_threshold": 0.80,
    "freshness_hours": {"observed_at": 6, "generated_at": 1},
}


def evaluate_profile(data, profile, evaluation_time):
    """Evaluate one profile against graph-derived data at an explicit time."""
    failures = []
    details = {}
    _require_positive_rul(data, failures)
    _require_nonempty(data, "model_identifier", "model_identifier_required", failures)
    _require_nonempty(data, "model_version", "model_version_required", failures)
    _require_nonempty(data, "provenance_id", "provenance_required", failures)

    confidence = _finite_number(data.get("confidence"))
    threshold = profile["confidence_threshold"]
    details["confidence"] = {"value": confidence, "threshold": threshold}
    if confidence is None:
        failures.append("confidence_invalid")
    elif confidence < threshold:
        failures.append("confidence_threshold")

    as_of = _parse_timestamp(evaluation_time)
    observed_at = _parse_timestamp(data.get("observed_at"))
    generated_at = _parse_timestamp(data.get("generated_at"))
    times_valid = as_of is not None and observed_at is not None and generated_at is not None
    if times_valid:
        times_valid = observed_at <= generated_at <= as_of
    details["temporal_context"] = {
        "observed_at": data.get("observed_at"),
        "generated_at": data.get("generated_at"),
        "evaluation_time": evaluation_time,
        "ordered_and_timezone_aware": times_valid,
    }
    if not times_valid:
        failures.append("temporal_context_invalid")
    else:
        ages = {
            "observed_at": (as_of - observed_at).total_seconds() / 3600,
            "generated_at": (as_of - generated_at).total_seconds() / 3600,
        }
        details["freshness"] = {"ages_hours": ages, "limits_hours": dict(profile["freshness_hours"])}
        for field, age in ages.items():
            limit = profile["freshness_hours"][field]
            if age > limit:
                failures.append(f"{field}_stale")

    return {
        "profile_id": profile["id"],
        "profile_version": profile["version"],
        "accepted": not failures,
        "failed_conditions": tuple(failures),
        "details": details,
    }


def _require_positive_rul(data, failures):
    value = _finite_number(data.get("rul_hours"))
    if value is None:
        failures.append("rul_value_invalid")
    elif value <= 0:
        failures.append("rul_must_be_positive")


def _finite_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _require_nonempty(data, field, condition, failures):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        failures.append(condition)


def _parse_timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)