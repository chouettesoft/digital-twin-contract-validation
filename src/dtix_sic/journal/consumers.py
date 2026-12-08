"""Purpose-specific consumer target mappings for the journal experiment."""


def map_maintenance_target(data):
    """Map accepted BPOC data to the maintenance planning schema."""
    return {
        "component": {
            "component_id": data["component_id"],
            "parent_turbine_id": data["parent_turbine_id"],
        },
        "remaining_life": {
            "value": data["rul_hours"],
            "unit": "hours",
            "confidence": data["confidence"],
        },
        "prediction_model": {
            "identifier": data["model_identifier"],
            "version": data["model_version"],
        },
        "generated_at": data["generated_at"],
    }


def map_operations_target(data):
    """Map accepted BPOC data to the operations monitoring schema."""
    return {
        "asset": {
            "componentId": data["component_id"],
            "turbineId": data["parent_turbine_id"],
        },
        "rulHours": data["rul_hours"],
        "confidenceScore": data["confidence"],
        "sourceSystem": data["provenance_id"],
        "time": {
            "observedAt": data["observed_at"],
            "generatedAt": data["generated_at"],
        },
    }