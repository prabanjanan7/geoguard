"""RFC 7946 geometry and feature models for WGS84 coordinates."""

from datetime import datetime
from typing import Annotated, Literal, TypeAlias

from pydantic import Field, model_validator

from .common import BoundingBox, ContractModel, DamageLevel, ObjectClass, SourceType

DAMAGE_CLASSES = {ObjectClass.BUILDING, ObjectClass.ROAD, ObjectClass.FACILITY}
SATELLITE_FORBIDDEN = {ObjectClass.PERSON, ObjectClass.VEHICLE, ObjectClass.DEBRIS}
BOX_CLASSES = {
    ObjectClass.PERSON,
    ObjectClass.VEHICLE,
    ObjectClass.BUILDING,
    ObjectClass.FACILITY,
    ObjectClass.DEBRIS,
}

Longitude: TypeAlias = Annotated[float, Field(ge=-180, le=180)]
Latitude: TypeAlias = Annotated[float, Field(ge=-90, le=90)]
Position: TypeAlias = tuple[Longitude, Latitude]
Ring: TypeAlias = Annotated[list[Position], Field(min_length=4)]


class PointGeometry(ContractModel):
    """A GeoJSON point in `[longitude, latitude]` order."""

    type: Literal["Point"]
    coordinates: Position


class LineStringGeometry(ContractModel):
    """A GeoJSON line with at least two positions."""

    type: Literal["LineString"]
    coordinates: Annotated[list[Position], Field(min_length=2)]


class PolygonGeometry(ContractModel):
    """A GeoJSON polygon with closed linear rings."""

    type: Literal["Polygon"]
    coordinates: Annotated[list[Ring], Field(min_length=1)]

    @model_validator(mode="after")
    def rings_are_closed(self) -> "PolygonGeometry":
        """Reject rings whose first and last positions do not match."""
        if any(ring[0] != ring[-1] for ring in self.coordinates):
            raise ValueError("polygon rings must be closed")
        return self


GeoJSONGeometry: TypeAlias = Annotated[
    PointGeometry | LineStringGeometry | PolygonGeometry,
    Field(discriminator="type"),
]


class FeatureProperties(ContractModel):
    """Properties exported for one detection feature."""

    id: str = Field(min_length=1)
    track_id: str | None = None
    object_class: ObjectClass
    bounding_box: BoundingBox | None = None
    timestamp: datetime
    source: SourceType
    damage_level: DamageLevel | None = None
    confidence: float = Field(ge=0, le=1)
    synthetic: bool


class Feature(ContractModel):
    """GeoJSON feature sharing the detection contract's properties."""

    type: Literal["Feature"]
    geometry: GeoJSONGeometry
    properties: FeatureProperties

    @model_validator(mode="after")
    def follows_detection_geometry_rules(self) -> "Feature":
        """Keep exported GeoJSON consistent with the detection contract."""
        object_class = self.properties.object_class
        source = self.properties.source
        if source is not SourceType.UAV:
            if object_class in SATELLITE_FORBIDDEN:
                raise ValueError("satellite sources cannot produce person, vehicle, or debris")
            if self.properties.bounding_box is not None:
                raise ValueError("satellite features do not use pixel bounding boxes")
            if not isinstance(self.geometry, PolygonGeometry):
                raise ValueError("satellite features must use polygon geometry")
        elif object_class in BOX_CLASSES:
            if not isinstance(self.geometry, PointGeometry):
                raise ValueError("discrete UAV features must use point geometry")
            if self.properties.bounding_box is None:
                raise ValueError("UAV point features require a bounding_box")
        elif object_class is ObjectClass.ROAD:
            if not isinstance(self.geometry, (LineStringGeometry, PolygonGeometry)):
                raise ValueError("UAV road geometry must be a line or polygon")
        elif object_class is ObjectClass.FLOODED_AREA and not isinstance(
            self.geometry, PolygonGeometry
        ):
            raise ValueError("UAV flooded_area geometry must be a polygon")
        if object_class not in DAMAGE_CLASSES and self.properties.damage_level is not None:
            raise ValueError("damage_level is only valid for building, road, and facility")
        return self


class FeatureCollection(ContractModel):
    """Top-level GeoJSON feature collection."""

    type: Literal["FeatureCollection"]
    features: list[Feature]
