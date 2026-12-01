"""CSV contract and validators for detection exports."""

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from typing import Literal

from pydantic import Field, TypeAdapter, model_validator

from .common import ContractModel, DamageLevel, ObjectClass, SourceType

CSV_COLUMNS = (
    "id",
    "track_id",
    "object_class",
    "x_min",
    "y_min",
    "x_max",
    "y_max",
    "lat",
    "lon",
    "timestamp",
    "source",
    "damage_level",
    "confidence",
    "crs",
)


class DetectionCSVRow(ContractModel):
    """One CSV row in the exact documented export shape."""

    id: str = Field(min_length=1)
    track_id: str | None
    object_class: ObjectClass
    x_min: float | None = Field(default=None, ge=0)
    y_min: float | None = Field(default=None, ge=0)
    x_max: float | None = Field(default=None, ge=0)
    y_max: float | None = Field(default=None, ge=0)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    timestamp: datetime
    source: SourceType
    damage_level: DamageLevel | None
    confidence: float = Field(ge=0, le=1)
    crs: Literal["EPSG:4326"]

    @model_validator(mode="before")
    @classmethod
    def blank_optional_cells_are_null(cls, data: object) -> object:
        """Convert contractually empty nullable cells into Python nulls."""
        if isinstance(data, dict):
            data = data.copy()
            for field_name in (
                "track_id",
                "x_min",
                "y_min",
                "x_max",
                "y_max",
                "damage_level",
            ):
                if data.get(field_name) == "":
                    data[field_name] = None
        return data

    @model_validator(mode="after")
    def bounding_box_is_complete_and_ordered(self) -> "DetectionCSVRow":
        """Require either four box coordinates or four empty cells."""
        edges = (self.x_min, self.y_min, self.x_max, self.y_max)
        if any(edge is None for edge in edges) and any(edge is not None for edge in edges):
            raise ValueError("CSV bounding box columns must be all present or all empty")
        if (
            self.x_min is not None
            and self.y_min is not None
            and self.x_max is not None
            and self.y_max is not None
            and (self.x_max <= self.x_min or self.y_max <= self.y_min)
        ):
            raise ValueError("CSV bounding box must have positive width and height")
        return self


_ROW_ADAPTER = TypeAdapter(DetectionCSVRow)


def validate_csv_header(header: Sequence[str]) -> None:
    """Reject missing, reordered, or extra CSV columns."""
    if tuple(header) != CSV_COLUMNS:
        raise ValueError(f"CSV header must match the contract: {','.join(CSV_COLUMNS)}")


def validate_csv_rows(rows: Iterable[Mapping[str, object]]) -> list[DetectionCSVRow]:
    """Parse rows against the strict export model."""
    return [_ROW_ADAPTER.validate_python(row) for row in rows]
