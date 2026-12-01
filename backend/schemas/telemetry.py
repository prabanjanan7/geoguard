"""Per-frame UAV telemetry contracts."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field

from .common import ContractModel
from .geojson import Latitude, Longitude

PositiveFloat = Annotated[float, Field(gt=0)]
NonNegativeFloat = Annotated[float, Field(ge=0)]


class UAVPosition(ContractModel):
    """WGS84 position and altitude for a UAV frame."""

    lat: Latitude
    lon: Longitude
    agl_m: NonNegativeFloat
    msl_m: NonNegativeFloat | None = None


class Attitude(ContractModel):
    """Gimbal attitude under the documented NED convention."""

    roll_deg: float = Field(ge=-180, le=180)
    pitch_deg: float = Field(ge=-90, le=90)
    yaw_deg: float = Field(ge=0, lt=360)
    frame: Literal["gimbal"]
    convention: Literal["NED_ZYX_intrinsic"]
    yaw_reference: Literal["true_north"]
    pitch_zero: Literal["horizon"]


class Distortion(ContractModel):
    """Brown-Conrady lens distortion parameters."""

    model: Literal["brown_conrady"]
    k1: float
    k2: float
    p1: float
    p2: float
    k3: float


class Camera(ContractModel):
    """Camera intrinsics and image dimensions."""

    focal_px: tuple[PositiveFloat, PositiveFloat]
    principal_point_px: tuple[NonNegativeFloat, NonNegativeFloat]
    image_size_px: tuple[Annotated[int, Field(gt=0)], Annotated[int, Field(gt=0)]]
    distortion: Distortion


class TelemetryFrame(ContractModel):
    """Telemetry associated with one video frame."""

    frame_index: int = Field(ge=0)
    timestamp: datetime
    time_offset_s: float
    uav: UAVPosition
    attitude: Attitude
    camera: Camera


class TelemetryBatch(ContractModel):
    """A fixture or ingest batch of telemetry frames."""

    synthetic: bool
    frames: Annotated[list[TelemetryFrame], Field(min_length=1)]
