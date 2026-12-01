"""Terrain samplers used by ray-ground intersection."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import floor, isfinite
from typing import Protocol


class DEMError(ValueError):
    """Raised when terrain data cannot be sampled at a requested location."""


class ElevationModel(Protocol):
    """Interface for an elevation model whose heights are metres MSL."""

    def sample_elevation_m(self, lat_deg: float, lon_deg: float) -> float:
        """Return terrain elevation in metres MSL at a WGS84 position."""


@dataclass(frozen=True)
class GridDEM:
    """Bilinear sampler for a regular grid of WGS84 elevation samples.

    The origin is the coordinate of row 0, column 0. Steps may be negative,
    which supports the common north-up layout whose latitude decreases by row.
    """

    rows: Sequence[Sequence[float]]
    lon_origin_deg: float
    lat_origin_deg: float
    lon_step_deg: float
    lat_step_deg: float

    def __post_init__(self) -> None:
        """Reject grids that cannot support bilinear interpolation."""
        if len(self.rows) < 2 or len(self.rows[0]) < 2:
            raise ValueError("DEM grid must have at least 2 rows and 2 columns")
        width = len(self.rows[0])
        if any(len(row) != width for row in self.rows):
            raise ValueError("DEM grid rows must have equal width")
        if self.lon_step_deg == 0 or self.lat_step_deg == 0:
            raise ValueError("DEM grid steps must be non-zero")

    def sample_elevation_m(self, lat_deg: float, lon_deg: float) -> float:
        """Return a bilinearly interpolated height or raise outside the tile."""
        col = (lon_deg - self.lon_origin_deg) / self.lon_step_deg
        row = (lat_deg - self.lat_origin_deg) / self.lat_step_deg
        height = len(self.rows)
        width = len(self.rows[0])
        if col < 0 or row < 0 or col > width - 1 or row > height - 1:
            raise DEMError("requested position is outside the DEM tile")

        col0 = min(floor(col), width - 2)
        row0 = min(floor(row), height - 2)
        dx = col - col0
        dy = row - row0
        samples = (
            self.rows[row0][col0],
            self.rows[row0][col0 + 1],
            self.rows[row0 + 1][col0],
            self.rows[row0 + 1][col0 + 1],
        )
        if any(not isfinite(value) for value in samples):
            raise DEMError("DEM interpolation touches a missing or non-finite sample")
        top = samples[0] * (1 - dx) + samples[1] * dx
        bottom = samples[2] * (1 - dx) + samples[3] * dx
        return top * (1 - dy) + bottom * dy
