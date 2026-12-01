"""Contract tests for Phase 1 schemas and fixtures."""

import json
from pathlib import Path
from typing import Any, cast

import pytest
from pydantic import ValidationError

from backend.schemas import Detection, Feature, FeatureCollection, ResultEnvelope, TelemetryBatch
from backend.schemas.common import Anchor
from backend.schemas.csv import CSV_COLUMNS, validate_csv_header, validate_csv_rows
from backend.schemas.geojson import PolygonGeometry
from backend.schemas.resources import ResourceInventoryBatch

SAMPLES = Path(__file__).parents[2] / "data" / "samples"


def _read_sample(name: str) -> dict[str, Any]:
    """Read a checked-in JSON fixture."""
    return cast(dict[str, Any], json.loads((SAMPLES / name).read_text(encoding="utf-8")))


def test_synthetic_detection_fixture_validates_and_derives_anchor() -> None:
    detection = Detection.model_validate(_read_sample("detection.synthetic.json"))

    assert detection.synthetic is True
    assert detection.anchor is Anchor.BOTTOM_CENTER
    assert detection.model_dump(mode="json")["anchor"] == "bottom_center"


def test_unknown_detection_fields_are_forbidden() -> None:
    payload = _read_sample("detection.synthetic.json")
    payload["unexpected"] = True

    with pytest.raises(ValidationError):
        Detection.model_validate(payload)


def test_anchor_is_derived_even_when_caller_supplies_a_value() -> None:
    payload = _read_sample("detection.synthetic.json")
    payload["anchor"] = "center"

    detection = Detection.model_validate(payload)
    assert detection.anchor is Anchor.BOTTOM_CENTER


def test_satellite_cannot_claim_a_person_detection() -> None:
    payload = _read_sample("detection.synthetic.json")
    payload.update(object_class="person", source="satellite_sar", bounding_box=None)

    with pytest.raises(ValidationError, match="satellite sources"):
        Detection.model_validate(payload)


def test_polygon_requires_closed_ring_and_wgs84_coordinates() -> None:
    with pytest.raises(ValidationError, match="closed"):
        PolygonGeometry.model_validate(
            {"type": "Polygon", "coordinates": [[[80, 13], [81, 13], [81, 14], [80, 14]]]}
        )
    with pytest.raises(ValidationError):
        PolygonGeometry.model_validate(
            {
                "type": "Polygon",
                "coordinates": [[[181, 13], [181, 14], [180, 14], [181, 13]]],
            }
        )


def test_telemetry_and_resource_fixtures_validate_as_synthetic() -> None:
    telemetry = TelemetryBatch.model_validate(_read_sample("telemetry.synthetic.json"))
    resources = ResourceInventoryBatch.model_validate(_read_sample("resources.synthetic.json"))

    assert telemetry.synthetic is True
    assert resources.synthetic is True
    assert telemetry.frames[0].camera.image_size_px == (1920, 1080)


def test_result_envelope_and_geojson_fixture_validate() -> None:
    payload = _read_sample("result.synthetic.json")
    result = ResultEnvelope.model_validate(payload)
    collection = FeatureCollection.model_validate(payload["detections_geojson"])

    assert result.synthetic is True
    assert result.zones[0].road_status.value == "partially_blocked"
    assert len(collection.features) == 1


def test_geojson_features_follow_class_and_source_rules() -> None:
    feature = _read_sample("result.synthetic.json")["detections_geojson"]["features"][0]
    feature["properties"]["source"] = "satellite_sar"
    feature["properties"]["object_class"] = "person"
    feature["properties"]["bounding_box"] = None
    feature["properties"]["damage_level"] = None
    with pytest.raises(ValidationError, match="satellite sources"):
        Feature.model_validate(feature)

    feature["properties"]["source"] = "uav"
    feature["properties"]["object_class"] = "building"
    feature["properties"].pop("bounding_box")
    with pytest.raises(ValidationError, match="require a bounding_box"):
        Feature.model_validate(feature)


def test_no_road_path_requires_null_route_values() -> None:
    payload = _read_sample("result.synthetic.json")["plans"][0]["route"]
    payload.update(
        status="no_road_path",
        eta_source="none",
        distance_m=6400,
        eta_s=None,
        geometry=None,
    )

    from backend.schemas.results import Route

    with pytest.raises(ValidationError, match="no_road_path"):
        Route.model_validate(payload)


def test_csv_header_and_rows_follow_exact_contract() -> None:
    validate_csv_header(CSV_COLUMNS)
    with pytest.raises(ValueError, match="CSV header"):
        validate_csv_header((*CSV_COLUMNS, "synthetic"))

    row = {
        "id": "det_synthetic_001",
        "track_id": "trk_synthetic_001",
        "object_class": "building",
        "x_min": "412",
        "y_min": "288",
        "x_max": "530",
        "y_max": "391",
        "lat": "13.08301",
        "lon": "80.27112",
        "timestamp": "2026-11-20T10:15:04.120Z",
        "source": "uav",
        "damage_level": "severe",
        "confidence": "0.91",
        "crs": "EPSG:4326",
    }
    validated = validate_csv_rows([row])[0]
    assert validated.id == "det_synthetic_001"

    row.update(
        track_id="",
        x_min="",
        y_min="",
        x_max="",
        y_max="",
        damage_level="",
    )
    nullable = validate_csv_rows([row])[0]
    assert nullable.track_id is None
    assert nullable.damage_level is None
    assert nullable.x_min is None
