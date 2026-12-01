"""Camera ray, NED rotation, and terrain intersection for UAV detections."""

from dataclasses import dataclass, field
from math import atan2, cos, floor, hypot, isfinite, radians, sin, sqrt

from pyproj import Geod

from backend.schemas import Anchor, Detection, PointGeometry, SourceType
from backend.schemas.telemetry import Attitude, Camera, TelemetryFrame
from .dem import DEMError, ElevationModel

_WGS84 = Geod(ellps="WGS84")


class GeoreferenceError(ValueError):
    """Base error for a ray that cannot be georeferenced."""


class HorizonRayError(GeoreferenceError):
    """Raised when a camera ray is at or above the local horizon."""


class RayOutOfRangeError(GeoreferenceError):
    """Raised when the terrain intersection exceeds the configured range."""


class TerrainIntersectionError(GeoreferenceError):
    """Raised when the ray does not converge to a terrain intersection."""


@dataclass(frozen=True)
class CameraMount:
    """Camera-to-gimbal roll, pitch, and yaw offsets in degrees."""

    roll_deg: float = 0.0
    pitch_deg: float = 0.0
    yaw_deg: float = 0.0


@dataclass(frozen=True)
class ErrorBudget:
    """Uncertainty inputs used for the reported georeferencing estimate."""

    attitude_error_deg: float
    gnss_error_m: float
    dem_vertical_error_m: float

    def __post_init__(self) -> None:
        """Reject negative or non-finite uncertainty inputs."""
        if any(
            not isfinite(value) or value < 0
            for value in (
                self.attitude_error_deg,
                self.gnss_error_m,
                self.dem_vertical_error_m,
            )
        ):
            raise ValueError("error budget values must be finite and non-negative")


@dataclass(frozen=True)
class GeorefConfig:
    """Runtime limits and camera-to-gimbal calibration values."""

    max_range_m: float
    camera_mount: CameraMount = field(default_factory=CameraMount)
    error_budget: ErrorBudget = field(
        default_factory=lambda: ErrorBudget(
            attitude_error_deg=0.0,
            gnss_error_m=0.0,
            dem_vertical_error_m=0.0,
        )
    )
    dem_tolerance_m: float = 0.1
    max_dem_iterations: int = 10
    undistort_tolerance: float = 1e-12
    max_undistort_iterations: int = 20

    def __post_init__(self) -> None:
        """Validate limits so invalid values fail before processing frames."""
        if not isfinite(self.max_range_m) or self.max_range_m <= 0:
            raise ValueError("max_range_m must be finite and positive")
        if self.dem_tolerance_m <= 0 or self.max_dem_iterations < 1:
            raise ValueError("DEM tolerance and iteration limit must be positive")
        if self.undistort_tolerance <= 0 or self.max_undistort_iterations < 1:
            raise ValueError("undistortion tolerance and iteration limit must be positive")


@dataclass(frozen=True)
class GeorefResult:
    """Point, terrain hit, ray lengths, and uncertainty for one pixel."""

    geometry: PointGeometry
    pixel: tuple[float, float]
    north_east_down: tuple[float, float, float]
    slant_range_m: float
    horizontal_range_m: float
    terrain_elevation_m: float
    error_est_m: float


def pixel_for_detection(detection: Detection) -> tuple[float, float]:
    """Return the configured pixel anchor for a detection bounding box."""
    box = detection.bounding_box
    if box is None:
        raise GeoreferenceError("detection has no pixel bounding_box")
    x = (box.x_min + box.x_max) / 2
    y = box.y_max if detection.anchor is Anchor.BOTTOM_CENTER else (box.y_min + box.y_max) / 2
    return x, y


def undistort_pixel(pixel: tuple[float, float], camera: Camera, config: GeorefConfig) -> tuple[float, float]:
    """Invert Brown-Conrady distortion using bounded fixed-point iterations."""
    u, v = pixel
    fx, fy = camera.focal_px
    cx, cy = camera.principal_point_px
    x_distorted = (u - cx) / fx
    y_distorted = (v - cy) / fy
    distortion = camera.distortion
    x, y = x_distorted, y_distorted

    for _ in range(config.max_undistort_iterations):
        radius2 = x * x + y * y
        radial = 1 + distortion.k1 * radius2 + distortion.k2 * radius2**2
        radial += distortion.k3 * radius2**3
        if abs(radial) < 1e-15:
            raise GeoreferenceError("camera distortion model is singular at this pixel")
        x_projected = x * radial + 2 * distortion.p1 * x * y
        x_projected += distortion.p2 * (radius2 + 2 * x * x)
        y_projected = y * radial + distortion.p1 * (radius2 + 2 * y * y)
        y_projected += 2 * distortion.p2 * x * y
        dx = x_distorted - x_projected
        dy = y_distorted - y_projected
        x += dx
        y += dy
        if max(abs(dx), abs(dy)) <= config.undistort_tolerance:
            return x, y
    raise GeoreferenceError("Brown-Conrady undistortion did not converge")


def _rotate_frd(
    vector: tuple[float, float, float], roll_deg: float, pitch_deg: float, yaw_deg: float
) -> tuple[float, float, float]:
    """Apply intrinsic roll, pitch, yaw to a forward-right-down vector."""
    roll, pitch, yaw = map(radians, (roll_deg, pitch_deg, yaw_deg))
    x, y, z = vector
    cr, sr = cos(roll), sin(roll)
    x, y, z = x, cr * y - sr * z, sr * y + cr * z
    cp, sp = cos(pitch), sin(pitch)
    x, y, z = cp * x + sp * z, y, -sp * x + cp * z
    cy, sy = cos(yaw), sin(yaw)
    return cy * x - sy * y, sy * x + cy * y, z


def _unit(vector: tuple[float, float, float]) -> tuple[float, float, float]:
    """Return a unit 3-vector."""
    length = sqrt(sum(component * component for component in vector))
    if length == 0 or not isfinite(length):
        raise GeoreferenceError("camera ray is invalid")
    return tuple(component / length for component in vector)  # type: ignore[return-value]


def camera_ray_ned(
    pixel: tuple[float, float], camera: Camera, attitude: Attitude, config: GeorefConfig
) -> tuple[float, float, float]:
    """Convert a pixel into a unit local-NED ray under NED_ZYX_intrinsic."""
    x, y = undistort_pixel(pixel, camera, config)
    camera_frd = _unit((1.0, x, y))
    mount = config.camera_mount
    gimbal_frd = _rotate_frd(camera_frd, mount.roll_deg, mount.pitch_deg, mount.yaw_deg)
    return _unit(_rotate_frd(gimbal_frd, attitude.roll_deg, attitude.pitch_deg, attitude.yaw_deg))


def _point_at_range(
    lat_deg: float,
    lon_deg: float,
    direction: tuple[float, float, float],
    slant_range_m: float,
) -> tuple[float, float]:
    """Project a ray's north/east offset back onto the WGS84 ellipsoid."""
    north, east, _ = direction
    horizontal_m = slant_range_m * hypot(north, east)
    if horizontal_m == 0:
        return lon_deg, lat_deg
    azimuth_deg = (atan2(east, north) * 180 / 3.141592653589793) % 360
    lon, lat, _ = _WGS84.fwd(lon_deg, lat_deg, azimuth_deg, horizontal_m)
    return float(lon), float(lat)


def georeference_pixel(
    pixel: tuple[float, float],
    telemetry: TelemetryFrame,
    dem: ElevationModel,
    config: GeorefConfig,
) -> GeorefResult:
    """Intersect a camera ray with terrain and return a WGS84 Point."""
    width, height = telemetry.camera.image_size_px
    if not (0 <= pixel[0] <= width and 0 <= pixel[1] <= height):
        raise GeoreferenceError("pixel anchor lies outside the camera image")

    direction = camera_ray_ned(pixel, telemetry.camera, telemetry.attitude, config)
    north, east, down = direction
    if down <= 1e-9:
        raise HorizonRayError("camera ray is at or above the horizon")

    uav = telemetry.uav
    ground_at_uav = dem.sample_elevation_m(uav.lat, uav.lon)
    uav_msl = uav.msl_m if uav.msl_m is not None else uav.agl_m + ground_at_uav
    slant_range = (uav_msl - ground_at_uav) / down
    if slant_range <= 0:
        raise TerrainIntersectionError("UAV is not above the terrain at its position")
    if slant_range > config.max_range_m:
        raise RayOutOfRangeError("terrain intersection exceeds MAX_RANGE_M")

    terrain_elevation = ground_at_uav
    for _ in range(config.max_dem_iterations):
        lon, lat = _point_at_range(uav.lat, uav.lon, direction, slant_range)
        terrain_elevation = dem.sample_elevation_m(lat, lon)
        next_range = (uav_msl - terrain_elevation) / down
        if next_range <= 0:
            raise TerrainIntersectionError("ray does not descend to terrain")
        if next_range > config.max_range_m:
            raise RayOutOfRangeError("terrain intersection exceeds MAX_RANGE_M")
        if abs(next_range - slant_range) * down <= config.dem_tolerance_m:
            slant_range = next_range
            lon, lat = _point_at_range(uav.lat, uav.lon, direction, slant_range)
            terrain_elevation = dem.sample_elevation_m(lat, lon)
            vertical_error = abs((uav_msl - slant_range * down) - terrain_elevation)
            if vertical_error <= config.dem_tolerance_m:
                break
        slant_range = next_range
    else:
        raise TerrainIntersectionError("ray-ground intersection did not converge")

    horizontal_range = slant_range * hypot(north, east)
    dem_error_m = config.error_budget.dem_vertical_error_m * hypot(north, east) / down
    error_est_m = (
        slant_range * radians(config.error_budget.attitude_error_deg)
        + config.error_budget.gnss_error_m
        + dem_error_m
    )
    return GeorefResult(
        geometry=PointGeometry(type="Point", coordinates=(lon, lat)),
        pixel=pixel,
        north_east_down=direction,
        slant_range_m=slant_range,
        horizontal_range_m=horizontal_range,
        terrain_elevation_m=terrain_elevation,
        error_est_m=error_est_m,
    )


def georeference_detection(
    detection: Detection,
    telemetry: TelemetryFrame,
    dem: ElevationModel,
    config: GeorefConfig,
) -> Detection:
    """Return a validated Detection whose geometry is terrain georeferenced."""
    if detection.source is not SourceType.UAV:
        raise GeoreferenceError("only UAV detections can be georeferenced from telemetry")
    pixel = pixel_for_detection(detection)
    result = georeference_pixel(pixel, telemetry, dem, config)
    payload = detection.model_dump(mode="python")
    payload["geometry"] = result.geometry
    payload["georef_error_est_m"] = result.error_est_m
    return Detection.model_validate(payload)
