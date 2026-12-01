"""Ground-control-point evaluation; synthetic data never makes an accuracy report."""

from collections import defaultdict
from collections.abc import Sequence
from math import isfinite, sqrt

from pydantic import Field
from pyproj import Geod

from backend.schemas.common import ContractModel
from backend.schemas.geojson import Latitude, Longitude
from backend.schemas.results import GeorefEvaluation

_WGS84 = Geod(ellps="WGS84")


class ControlPointObservation(ContractModel):
    """Predicted and human-verified coordinates for one control point."""

    source: str = Field(min_length=1)
    predicted_lat: Latitude
    predicted_lon: Longitude
    reference_lat: Latitude
    reference_lon: Longitude
    synthetic: bool


def summarize_errors(errors_m: Sequence[float]) -> tuple[int, float, float, float]:
    """Return count, mean, RMSE, and maximum for finite non-negative errors."""
    if not errors_m:
        raise ValueError("at least one error measurement is required")
    if any(not isfinite(error) or error < 0 for error in errors_m):
        raise ValueError("error measurements must be finite and non-negative")
    count = len(errors_m)
    mean_error = sum(errors_m) / count
    rmse = sqrt(sum(error * error for error in errors_m) / count)
    return count, mean_error, rmse, max(errors_m)


def evaluate_gcp_errors(
    observations: Sequence[ControlPointObservation], *, target_m: float = 10.0
) -> GeorefEvaluation:
    """Measure geodesic errors against 20+ real held-out control points."""
    if len(observations) < 20:
        raise ValueError("georeferencing evaluation requires at least 20 control points")
    if any(observation.synthetic for observation in observations):
        raise ValueError("synthetic control points cannot produce georef_eval")
    if not isfinite(target_m) or target_m <= 0:
        raise ValueError("target_m must be finite and positive")

    errors_by_source: dict[str, list[float]] = defaultdict(list)
    all_errors: list[float] = []
    for observation in observations:
        _, _, distance_m = _WGS84.inv(
            observation.predicted_lon,
            observation.predicted_lat,
            observation.reference_lon,
            observation.reference_lat,
        )
        error_m = float(distance_m)
        all_errors.append(error_m)
        errors_by_source[observation.source].append(error_m)

    count, mean_error, rmse, max_error = summarize_errors(all_errors)
    per_source_mean = {
        source: summarize_errors(errors)[1] for source, errors in sorted(errors_by_source.items())
    }
    return GeorefEvaluation(
        synthetic=False,
        sample_count=count,
        mean_error_m=mean_error,
        rmse_m=rmse,
        max_error_m=max_error,
        per_source_mean_error_m=per_source_mean,
        target_m=target_m,
        passed=mean_error <= target_m,
    )
