"""Georeferencing functions and terrain samplers."""

from .dem import ElevationModel, GridDEM
from .evaluate import ControlPointObservation, evaluate_gcp_errors
from .georeference import (
    CameraMount,
    ErrorBudget,
    GeorefConfig,
    GeoreferenceError,
    GeorefResult,
    HorizonRayError,
    RayOutOfRangeError,
    TerrainIntersectionError,
    georeference_detection,
    georeference_pixel,
    pixel_for_detection,
)

__all__ = [
    "CameraMount",
    "ControlPointObservation",
    "ElevationModel",
    "ErrorBudget",
    "GeorefConfig",
    "GeorefResult",
    "GeoreferenceError",
    "GridDEM",
    "HorizonRayError",
    "RayOutOfRangeError",
    "TerrainIntersectionError",
    "evaluate_gcp_errors",
    "georeference_detection",
    "georeference_pixel",
    "pixel_for_detection",
]
