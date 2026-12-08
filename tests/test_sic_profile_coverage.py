"""Condition-level negative coverage for the versioned SIC profiles."""

import pytest

from dtix_sic.profiles import ENERGY_PROFILE, RUL_PROFILE, evaluate_profile


RUL_VALID = {
    "asset_id": "MACHINE-101", "information_type": "computed", "rul_hours": 240,
    "unit": "hours", "confidence": 0.95, "model_id": "RUL-Predictor",
    "model_version": "2.1", "latency_ms": 12,
}

ENERGY_VALID = {
    "asset_id": "MACHINE-101", "information_type": "acquired", "energy_kwh": 12.5,
    "unit": "KiloW-HR", "meter_id": "METER-501", "timestamp": "2026-11-01T10:00:00Z",
}


@pytest.mark.parametrize(
    ("field", "invalid_value", "rule_id"),
    [
        ("asset_id", "", "asset_identifier_required"),
        ("information_type", "acquired", "information_type_computed"),
        ("rul_hours", -1, "rul_hours_positive"),
        ("unit", "days", "rul_hours_positive"),
        ("confidence", 0.79, "confidence_minimum"),
        ("model_id", "", "model_identifier_required"),
        ("model_version", "", "model_version_required"),
        ("latency_ms", 50.1, "latency_limit"),
    ],
)
def test_rul_profile_condition_rejects_invalid_value(field, invalid_value, rule_id):
    result = evaluate_profile({**RUL_VALID, field: invalid_value}, RUL_PROFILE)

    assert result["valid"] is False
    assert any(error.startswith(f"{rule_id}:") for error in result["errors"])


@pytest.mark.parametrize(
    ("field", "invalid_value", "rule_id"),
    [
        ("asset_id", "", "asset_identifier_required"),
        ("information_type", "computed", "information_type_acquired"),
        ("energy_kwh", -0.1, "energy_non_negative"),
        ("unit", "kWh", "energy_unit"),
        ("meter_id", "", "meter_identifier_required"),
        ("timestamp", "", "timestamp_required"),
        ("timestamp", "2026-11-01T10:00:00", "timestamp_timezone_lexical"),
    ],
)
def test_energy_profile_condition_rejects_invalid_value(field, invalid_value, rule_id):
    result = evaluate_profile({**ENERGY_VALID, field: invalid_value}, ENERGY_PROFILE)

    assert result["valid"] is False
    assert any(error.startswith(f"{rule_id}:") for error in result["errors"])