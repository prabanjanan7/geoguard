"""Analytic georeferencing vectors and evaluator safeguards."""

import json
from math import isclose, radians, sqrt
from pathlib import Path
from typing import Any

import pytest
from pyproj import Geod

from backend.georef import (
    CameraMount,
    ControlPointObservation,
    ErrorBudget,
    GeorefConfig,
    GridDEM,
    HorizonRayError,
    RayOutOfRangeError,
    evaluate_gcp_errors,
    georeference_detection,
    georeference_pixel,
    pixel_for_detection,
)
from backend.georef.dem import DEMError
from backend.georef.evaluate import summarize_errors
from backend.schemas import Detection, TelemetryFrame

_SAMPLES = Path(__file__).parents[2] / "data" / "samples"
_WGS84 = Geod(ellps="WGS84")


class FlatDEM:
    """Flat sea-level terrain for analytic vectors."""

    def sample_elevation_m(self, lat_deg: float, lon_deg: float) -> float:
        return 0.0


class NorthSlopeDEM:
    """Terrain rising by a fixed fraction of northward distance."""

    def __init__(self, origin_lat: float, origin_lon: float, slope: float) -> None:
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.slope = slope

    def sample_elevation_m(self, lat_deg: float, lon_deg: float) -> float:
        azimuth, _, distance = _WGS84.inv(
            self.origin_lon, self.origin_lat, lon_deg, lat_deg
        )
        north_m = distance * __import__("math").cos(radians(azimuth))
        return self.slope * north_m


def _frame(
    *,
    lat: float = 13.0827,
    lon: float = 80.2707,
    roll: float = 0,
    pitch: float = -90,
    yaw: float = 0,
) -> TelemetryFrame:
    """Load the synthetic camera fixture with a selected attitude."""
    batch: dict[str, Any] = json.loads(
        (_SAMPLES / "telemetry.synthetic.json").read_text(encoding="utf-8")
    )
    frame = batch["frames"][0]
    frame["uav"].update(lat=lat, lon=lon, agl_m=100, msl_m=100)
    frame["attitude"].update(roll_deg=roll, pitch_deg=pitch, yaw_deg=yaw)
    return TelemetryFrame.model_validate(frame)


def _config(max_range_m: float = 10_000) -> GeorefConfig:
    return GeorefConfig(
        max_range_m=max_range_m,
        error_budget=ErrorBudget(
            attitude_error_deg=0.1,
            gnss_error_m=3,
            dem_vertical_error_m=2,
        ),
    )


def _distance_and_azimuth(
    frame: TelemetryFrame, result_lon: float, result_lat: float
) -> tuple[float, float]:
    azimuth, _, distance = _WGS84.inv(
        frame.uav.lon, frame.uav.lat, result_lon, result_lat
    )
    return float(distance), float(azimuth % 360)


def test_nadir_principal_point_returns_the_uav_position() -> None:
    frame = _frame()
    pixel = frame.camera.principal_point_px

    result = georeference_pixel(pixel, frame, FlatDEM(), _config())

    assert result.geometry.coordinates == (frame.uav.lon, frame.uav.lat)
    assert result.slant_range_m == pytest.approx(100)
    assert result.error_est_m == pytest.approx(3 + radians(0.1) * 100)


def test_pitch_minus_45_hits_100_metres_ahead_along_yaw() -> None:
    frame = _frame(pitch=-45, yaw=0)
    result = georeference_pixel(frame.camera.principal_point_px, frame, FlatDEM(), _config())
    distance, azimuth = _distance_and_azimuth(frame, *result.geometry.coordinates)

    assert distance == pytest.approx(100, abs=0.02)
    assert azimuth == pytest.approx(0, abs=0.02)


@pytest.mark.parametrize(("yaw", "expected_azimuth"), [(90, 90), (270, 270)])
def test_yaw_shifts_the_hit_east_or_west(yaw: float, expected_azimuth: float) -> None:
    frame = _frame(pitch=-45, yaw=yaw)
    result = georeference_pixel(frame.camera.principal_point_px, frame, FlatDEM(), _config())
    distance, azimuth = _distance_and_azimuth(frame, *result.geometry.coordinates)

    assert distance == pytest.approx(100, abs=0.02)
    assert azimuth == pytest.approx(expected_azimuth, abs=0.02)


def test_roll_sign_moves_right_of_center_to_opposite_sides() -> None:
    center = _frame().camera.principal_point_px
    right_pixel = (center[0] + 145, center[1])
    positive = _frame(roll=10)
    negative = _frame(roll=-10)

    positive_result = georeference_pixel(right_pixel, positive, FlatDEM(), _config())
    negative_result = georeference_pixel(right_pixel, negative, FlatDEM(), _config())
    _, positive_azimuth = _distance_and_azimuth(
        positive, *positive_result.geometry.coordinates
    )
    _, negative_azimuth = _distance_and_azimuth(
        negative, *negative_result.geometry.coordinates
    )

    assert 90 < positive_azimuth < 180
    assert 0 < negative_azimuth < 90


def test_sloped_dem_moves_intersection_toward_rising_terrain() -> None:
    frame = _frame(pitch=-45)
    dem = NorthSlopeDEM(frame.uav.lat, frame.uav.lon, slope=0.1)

    result = georeference_pixel(frame.camera.principal_point_px, frame, dem, _config())

    assert result.horizontal_range_m == pytest.approx(100 / 1.1, abs=0.5)
    assert result.terrain_elevation_m > 0


def test_horizon_ray_and_range_limit_raise_defined_errors() -> None:
    horizon = _frame(pitch=0)
    with pytest.raises(HorizonRayError):
        georeference_pixel(horizon.camera.principal_point_px, horizon, FlatDEM(), _config())

    nadir = _frame()
    with pytest.raises(RayOutOfRangeError):
        georeference_pixel(nadir.camera.principal_point_px, nadir, FlatDEM(), _config(50))


def test_grid_dem_bilinear_sampling_and_out_of_bounds_error() -> None:
    dem = GridDEM(
        rows=((0.0, 10.0), (20.0, 30.0)),
        lon_origin_deg=80,
        lat_origin_deg=13,
        lon_step_deg=1,
        lat_step_deg=1,
    )

    assert dem.sample_elevation_m(13.5, 80.5) == pytest.approx(15)
    with pytest.raises(DEMError, match="outside"):
        dem.sample_elevation_m(15, 80.5)


def test_detection_anchor_and_returned_point_follow_schema() -> None:
    detection = Detection.model_validate(
        json.loads((_SAMPLES / "detection.synthetic.json").read_text(encoding="utf-8"))
    )
    frame = _frame()
    updated = georeference_detection(detection, frame, FlatDEM(), _config())

    assert pixel_for_detection(detection) == (471, 391)
    assert updated.geometry.type == "Point"
    assert updated.georef_error_est_m is not None


def test_evaluator_summarizes_errors_but_rejects_synthetic_gcp_reports() -> None:
    count, mean_error, rmse, maximum = summarize_errors((3.0, 4.0))
    assert count == 2
    assert mean_error == pytest.approx(3.5)
    assert rmse == pytest.approx(sqrt(12.5))
    assert maximum == 4

    observation = ControlPointObservation(
        source="uav",
        predicted_lat=13,
        predicted_lon=80,
        reference_lat=13,
        reference_lon=80,
        synthetic=True,
    )
    with pytest.raises(ValueError, match="20 control points"):
        evaluate_gcp_errors([observation])
    with pytest.raises(ValueError, match="synthetic"):
        evaluate_gcp_errors([observation] * 20)
