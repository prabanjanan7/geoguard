"""Detection and provenance contracts."""

from datetime import datetime
from typing import Any

from pydantic import Field, model_validator

from .common import (
    Anchor,
    BoundingBox,
    ContractModel,
    DamageLevel,
    DamageSource,
    ObjectClass,
    SourceType,
)
from .geojson import GeoJSONGeometry, PointGeometry, PolygonGeometry

DAMAGE_CLASSES = {ObjectClass.BUILDING, ObjectClass.ROAD, ObjectClass.FACILITY}
SATELLITE_FORBIDDEN = {ObjectClass.PERSON, ObjectClass.VEHICLE, ObjectClass.DEBRIS}
BOX_CLASSES = {
    ObjectClass.PERSON,
    ObjectClass.VEHICLE,
    ObjectClass.BUILDING,
    ObjectClass.FACILITY,
    ObjectClass.DEBRIS,
}


class Provenance(ContractModel):
    """Model metadata and the origin of a damage estimate."""

    model_id: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    damage_source: DamageSource


class Detection(ContractModel):
    """Validated detection record shared across pipeline stages."""

    id: str = Field(min_length=1)
    track_id: str | None = None
    object_class: ObjectClass
    bounding_box: BoundingBox | None = None
    confidence: float = Field(ge=0, le=1)
    geometry: GeoJSONGeometry
    timestamp: datetime
    frame_index: int | None = Field(default=None, ge=0)
    source: SourceType
    anchor: Anchor = Anchor.CENTER
    damage_level: DamageLevel | None = None
    damage_confidence: float | None = Field(default=None, ge=0, le=1)
    georef_error_est_m: float | None = Field(default=None, ge=0)
    provenance: Provenance
    synthetic: bool

    @model_validator(mode="before")
    @classmethod
    def derive_anchor(cls, data: Any) -> Any:
        """Set anchor from object_class and ignore any caller-supplied value."""
        if isinstance(data, dict):
            data = data.copy()
            object_class = data.get("object_class")
            if object_class in BOX_CLASSES and object_class is not ObjectClass.DEBRIS:
                data["anchor"] = Anchor.BOTTOM_CENTER
            else:
                data["anchor"] = Anchor.CENTER
        return data

    @model_validator(mode="after")
    def matches_contract_rules(self) -> "Detection":
        """Check class, source, geometry, and optional-field relationships."""
        is_satellite = self.source is not SourceType.UAV
        if is_satellite and self.object_class in SATELLITE_FORBIDDEN:
            raise ValueError("satellite sources cannot produce person, vehicle, or debris")
        if self.object_class not in DAMAGE_CLASSES and self.damage_level is not None:
            raise ValueError("damage_level is only valid for building, road, and facility")
        if self.object_class not in DAMAGE_CLASSES and self.damage_confidence is not None:
            raise ValueError("damage_confidence is only valid for damage classes")
        if is_satellite and self.bounding_box is not None:
            raise ValueError("satellite detections do not use pixel bounding boxes")

        geometry_type = self.geometry.type
        if is_satellite:
            if not isinstance(self.geometry, PolygonGeometry):
                raise ValueError("satellite detections must use polygon geometry")
            return self

        if self.object_class in BOX_CLASSES:
            if not isinstance(self.geometry, PointGeometry):
                raise ValueError("discrete UAV detections must use point geometry")
            if self.bounding_box is None:
                raise ValueError("UAV point detections require a bounding_box")
        elif self.object_class is ObjectClass.ROAD:
            if geometry_type not in ("LineString", "Polygon"):
                raise ValueError("UAV road geometry must be a line or polygon")
        elif self.object_class is ObjectClass.FLOODED_AREA and not isinstance(
            self.geometry, PolygonGeometry
        ):
            raise ValueError("UAV flooded_area geometry must be a polygon")
        return self
