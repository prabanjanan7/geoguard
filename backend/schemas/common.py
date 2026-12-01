"""Shared strict model configuration and contract enums."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ContractModel(BaseModel):
    """Base for payload models that reject undeclared fields."""

    model_config = ConfigDict(extra="forbid")


class BoundingBox(ContractModel):
    """Pixel-space bounding box with a positive area."""

    x_min: float = Field(ge=0)
    y_min: float = Field(ge=0)
    x_max: float = Field(ge=0)
    y_max: float = Field(ge=0)

    @model_validator(mode="after")
    def has_positive_area(self) -> "BoundingBox":
        """Require right/bottom edges to lie beyond left/top edges."""
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError("bounding box must have positive width and height")
        return self


class ObjectClass(StrEnum):
    """Supported object classes from the architecture contract."""

    PERSON = "person"
    VEHICLE = "vehicle"
    BUILDING = "building"
    ROAD = "road"
    FLOODED_AREA = "flooded_area"
    DEBRIS = "debris"
    FACILITY = "facility"


class SourceType(StrEnum):
    """Source that produced a detection."""

    UAV = "uav"
    SATELLITE_OPTICAL = "satellite_optical"
    SATELLITE_SAR = "satellite_sar"


class DamageLevel(StrEnum):
    """Damage labels used only for buildings, roads, and facilities."""

    NONE = "none"
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    DESTROYED = "destroyed"


class DamageSource(StrEnum):
    """Method used to assign a damage label."""

    CLASSIFIER = "classifier"
    GEMINI_ESTIMATE = "gemini_estimate"
    SAR_CHANGE = "sar_change"
    NONE = "none"


class Anchor(StrEnum):
    """Pixel anchor used when a detection is georeferenced."""

    BOTTOM_CENTER = "bottom_center"
    CENTER = "center"


class JobState(StrEnum):
    """Public job lifecycle states."""

    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    INSTANCE_RESTARTED = "instance_restarted"


class RoadStatus(StrEnum):
    """Road accessibility summary for a zone."""

    OPEN = "open"
    PARTIALLY_BLOCKED = "partially_blocked"
    BLOCKED = "blocked"


class RouteStatus(StrEnum):
    """Routing outcome."""

    OK = "ok"
    NO_ROAD_PATH = "no_road_path"


class EtaSource(StrEnum):
    """Source used to estimate a route ETA."""

    OSM_GRAPH_SPEED_MODEL = "osm_graph_speed_model"
    OSRM_FALLBACK = "osrm_fallback"
    NONE = "none"


class ResourceType(StrEnum):
    """Resource inventory types."""

    RESCUE_TEAM = "rescue_team"
    BOAT = "boat"
    AMBULANCE = "ambulance"
    MEDICAL_KIT = "medical_kit"
    FOOD_PACK = "food_pack"
    WATER_PACK = "water_pack"
    HEAVY_MACHINERY = "heavy_machinery"


class VehicleClass(StrEnum):
    """Vehicle capability used by the route planner."""

    LIGHT = "light"
    HEAVY = "heavy"
    BOAT = "boat"
    AIR = "air"
    NONE = "none"
