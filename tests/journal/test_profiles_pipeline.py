from datetime import datetime, timezone

import pytest

from dtix_sic.journal import pipeline
from dtix_sic.journal.model import build_wind_gearbox_graph
from dtix_sic.journal.pipeline import run_wind_gearbox_exchange
from dtix_sic.journal.profiles import MAINTENANCE_SIC, OPERATIONS_SIC, evaluate_profile


EVALUATION_TIME = "2026-12-01T10:00:00Z"


def valid_payload(confidence=0.95):
    return {
        "asset": {"id": "GBX-017", "parent": {"id": "WT-017"}},
        "prediction": {"rul": {"value": 240, "unit": "hours"}, "confidence": confidence},
        "model": {"id": "gearbox-rul", "version": "3.2"},
        "source": {"systemId": "SCADA-7", "context": {"bearingTempC": 78.4}},
        "temporal": {"observedAt": "2026-12-01T08:00:00Z", "generatedAt": "2026-12-01T09:00:00Z"},
    }


@pytest.fixture
def valid_data():
    graph = build_wind_gearbox_graph(valid_payload())
    from dtix_sic.journal.data import extract_sic_data

    return extract_sic_data(graph, "GBX-017")


def test_both_profiles_accept_valid_graph_data(valid_data):
    assert evaluate_profile(valid_data, MAINTENANCE_SIC, EVALUATION_TIME)["accepted"] is True
    assert evaluate_profile(valid_data, OPERATIONS_SIC, EVALUATION_TIME)["accepted"] is True


def test_maintenance_rejects_085_while_operations_accepts(valid_data):
    valid_data["confidence"] = 0.85
    assert "confidence_threshold" in evaluate_profile(valid_data, MAINTENANCE_SIC, EVALUATION_TIME)["failed_conditions"]
    assert evaluate_profile(valid_data, OPERATIONS_SIC, EVALUATION_TIME)["accepted"] is True


@pytest.mark.parametrize("value", [0, -0.1])
def test_both_profiles_reject_non_positive_rul(valid_data, value):
    valid_data["rul_hours"] = value
    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        assert "rul_must_be_positive" in evaluate_profile(valid_data, profile, EVALUATION_TIME)["failed_conditions"]


@pytest.mark.parametrize(
    ("field", "condition"),
    [("model_identifier", "model_identifier_required"),
     ("model_version", "model_version_required"),
     ("provenance_id", "provenance_required")],
)
def test_both_profiles_reject_missing_identity_metadata(valid_data, field, condition):
    valid_data[field] = None
    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        assert condition in evaluate_profile(valid_data, profile, EVALUATION_TIME)["failed_conditions"]


@pytest.mark.parametrize(
    ("field", "value"),
    [("observed_at", "not-a-date"), ("generated_at", "2026-12-01T08:00:00"),
     ("observed_at", "2026-12-01T10:00:00Z")],
)
def test_both_profiles_reject_missing_malformed_or_reversed_time(valid_data, field, value):
    valid_data[field] = value
    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        assert "temporal_context_invalid" in evaluate_profile(valid_data, profile, EVALUATION_TIME)["failed_conditions"]


def test_freshness_limits_are_profile_specific(valid_data):
    valid_data["observed_at"] = "2026-12-01T02:00:00Z"
    valid_data["generated_at"] = "2026-12-01T09:30:00Z"
    assert evaluate_profile(valid_data, MAINTENANCE_SIC, EVALUATION_TIME)["accepted"] is True
    operations = evaluate_profile(valid_data, OPERATIONS_SIC, EVALUATION_TIME)
    assert "observed_at_stale" in operations["failed_conditions"]


def test_generated_time_freshness_is_independently_configured(valid_data):
    valid_data["generated_at"] = "2026-12-01T08:30:00Z"
    assert evaluate_profile(valid_data, MAINTENANCE_SIC, EVALUATION_TIME)["accepted"] is True
    operations = evaluate_profile(valid_data, OPERATIONS_SIC, EVALUATION_TIME)
    assert "generated_at_stale" in operations["failed_conditions"]


def test_timezone_aware_but_impossible_calendar_date_is_rejected(valid_data):
    valid_data["observed_at"] = "2026-02-30T08:00:00Z"
    result = evaluate_profile(valid_data, OPERATIONS_SIC, EVALUATION_TIME)

    assert "temporal_context_invalid" in result["failed_conditions"]


@pytest.mark.parametrize("field", ["observed_at", "generated_at"])
def test_missing_temporal_value_is_rejected(valid_data, field):
    valid_data[field] = None

    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(valid_data, profile, EVALUATION_TIME)
        assert "temporal_context_invalid" in result["failed_conditions"]


@pytest.mark.parametrize(
    ("observed_at", "generated_at"),
    [
        ("2026-12-01T10:01:00Z", "2026-12-01T10:02:00Z"),
        ("2026-12-01T09:00:00Z", "2026-12-01T10:01:00Z"),
    ],
)
def test_future_observed_or_generated_time_is_rejected(valid_data, observed_at, generated_at):
    valid_data["observed_at"] = observed_at
    valid_data["generated_at"] = generated_at

    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(valid_data, profile, EVALUATION_TIME)
        assert "temporal_context_invalid" in result["failed_conditions"]


@pytest.mark.parametrize(
    ("observed_at", "generated_at"),
    [
        ("2026-12-01T04:00:00-05:00", "2026-12-01T05:30:00-04:00"),
        ("2026-12-01T09:00:00Z", "2026-12-01T09:30:00Z"),
    ],
)
def test_timezone_offsets_are_normalized_to_equivalent_instants(valid_data, observed_at, generated_at):
    valid_data["observed_at"] = observed_at
    valid_data["generated_at"] = generated_at

    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(valid_data, profile, EVALUATION_TIME)
        assert result["accepted"] is True
        assert result["details"]["freshness"]["ages_hours"] == {
            "observed_at": 1.0,
            "generated_at": 0.5,
        }


@pytest.mark.parametrize(
    ("observed_at", "generated_at"),
    [
        ("2026-12-01T09:31:00Z", "2026-12-01T09:30:00Z"),
        ("2026-12-01T09:00:00", "2026-12-01T09:30:00Z"),
        ("2026-12-01T09:00:00Z", "2026-12-01T09:30:00"),
    ],
)
def test_reversed_or_timezone_naive_context_is_rejected(valid_data, observed_at, generated_at):
    valid_data["observed_at"] = observed_at
    valid_data["generated_at"] = generated_at

    for profile in (MAINTENANCE_SIC, OPERATIONS_SIC):
        result = evaluate_profile(valid_data, profile, EVALUATION_TIME)
        assert "temporal_context_invalid" in result["failed_conditions"]


@pytest.mark.parametrize(
    ("profile", "observed_at", "generated_at"),
    [
        (MAINTENANCE_SIC, "2026-11-30T10:00:00Z", "2026-11-30T10:00:00Z"),
        (OPERATIONS_SIC, "2026-12-01T04:00:00Z", "2026-12-01T09:00:00Z"),
    ],
)
def test_exact_freshness_boundaries_pass(valid_data, profile, observed_at, generated_at):
    valid_data["observed_at"] = observed_at
    valid_data["generated_at"] = generated_at

    result = evaluate_profile(valid_data, profile, EVALUATION_TIME)

    assert result["accepted"] is True


@pytest.mark.parametrize(
    ("profile", "observed_at", "generated_at", "expected_failure"),
    [
        (MAINTENANCE_SIC, "2026-11-30T09:59:59Z", "2026-11-30T10:00:00Z", "observed_at_stale"),
        (MAINTENANCE_SIC, "2026-11-30T09:59:59Z", "2026-11-30T09:59:59Z", "generated_at_stale"),
        (OPERATIONS_SIC, "2026-12-01T03:59:59Z", "2026-12-01T09:00:00Z", "observed_at_stale"),
        (OPERATIONS_SIC, "2026-12-01T03:59:59Z", "2026-12-01T08:59:59Z", "generated_at_stale"),
    ],
)
def test_one_second_beyond_each_freshness_boundary_fails(valid_data, profile, observed_at, generated_at, expected_failure):
    valid_data["observed_at"] = observed_at
    valid_data["generated_at"] = generated_at

    result = evaluate_profile(valid_data, profile, EVALUATION_TIME)

    assert result["accepted"] is False
    assert expected_failure in result["failed_conditions"]


@pytest.mark.parametrize("threshold", [0.70, 0.80, 0.90, 0.95])
def test_sensitivity_thresholds_change_outcome_without_mutating_graph(threshold):
    from copy import deepcopy

    graph = build_wind_gearbox_graph(valid_payload(confidence=0.85))
    before = set(graph)
    from dtix_sic.journal.data import extract_sic_data

    data = extract_sic_data(graph, "GBX-017")
    profile = deepcopy(MAINTENANCE_SIC)
    profile["confidence_threshold"] = threshold
    result = evaluate_profile(data, profile, EVALUATION_TIME)

    assert set(graph) == before
    assert result["accepted"] is (0.85 >= threshold)
    assert ("confidence_threshold" in result["failed_conditions"]) is (0.85 < threshold)


def test_pipeline_constructs_and_extracts_once_and_evaluates_both(monkeypatch):
    calls = {"build": 0, "extract": 0}
    extracted = []
    original_build = pipeline.build_wind_gearbox_graph
    original_extract = pipeline.extract_sic_data
    original_evaluate = pipeline.evaluate_profile

    def build_once(payload):
        calls["build"] += 1
        return original_build(payload)

    def extract_once(graph, component_id):
        calls["extract"] += 1
        data = original_extract(graph, component_id)
        extracted.append(data)
        return data

    evaluated_data = []

    def evaluate_each(data, profile, evaluation_time):
        evaluated_data.append(data)
        return original_evaluate(data, profile, evaluation_time)

    monkeypatch.setattr(pipeline, "build_wind_gearbox_graph", build_once)
    monkeypatch.setattr(pipeline, "extract_sic_data", extract_once)
    monkeypatch.setattr(pipeline, "evaluate_profile", evaluate_each)
    result = run_wind_gearbox_exchange(valid_payload(0.85), EVALUATION_TIME)

    assert calls == {"build": 1, "extract": 1}
    assert len(evaluated_data) == 2
    assert evaluated_data[0] is evaluated_data[1] is extracted[0] is result["sic_data"]
    assert result["maintenance"]["accepted"] is False
    assert result["operations"]["accepted"] is True


def test_distinct_consumer_payloads_are_generated_only_for_accepted_profiles():
    result = run_wind_gearbox_exchange(valid_payload(0.85), EVALUATION_TIME)

    assert result["maintenance"]["consumer_payload"] is None
    assert result["operations"]["accepted"] is True
    assert result["operations"]["consumer_payload"] == {
        "asset": {"componentId": "GBX-017", "turbineId": "WT-017"},
        "rulHours": 240.0,
        "confidenceScore": 0.85,
        "sourceSystem": "SCADA-7",
        "time": {
            "observedAt": "2026-12-01T08:00:00Z",
            "generatedAt": "2026-12-01T09:00:00Z",
        },
    }


def test_accepted_profiles_receive_distinct_consumer_schemas():
    result = run_wind_gearbox_exchange(valid_payload(), EVALUATION_TIME)
    maintenance = result["maintenance"]["consumer_payload"]
    operations = result["operations"]["consumer_payload"]

    assert maintenance is not None and operations is not None
    assert "remaining_life" in maintenance and "rulHours" not in maintenance
    assert "rulHours" in operations and "remaining_life" not in operations
    assert maintenance["component"]["component_id"] == operations["asset"]["componentId"]


def test_shacl_failure_blocks_both_profiles_and_all_consumer_payloads():
    payload = valid_payload()
    del payload["temporal"]["observedAt"]

    result = run_wind_gearbox_exchange(payload, EVALUATION_TIME)

    assert result["shacl"]["conforms"] is False
    assert result["sic_data"] is None
    assert result["maintenance"]["failed_conditions"] == ("shacl_nonconformance",)
    assert result["operations"]["failed_conditions"] == ("shacl_nonconformance",)
    assert result["maintenance"]["consumer_payload"] is None
    assert result["operations"]["consumer_payload"] is None