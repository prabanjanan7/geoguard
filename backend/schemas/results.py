"""Result, zone, route, and response-plan contracts."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, model_validator

from .common import (
    ContractModel,
    EtaSource,
    JobState,
    ResourceType,
    RoadStatus,
    RouteStatus,
)
from .geojson import FeatureCollection, Latitude, LineStringGeometry, Longitude, PolygonGeometry

UnitInterval = Annotated[float, Field(ge=0, le=1)]


class SourceRecord(ContractModel):
    """Data source metadata included in an assessment result."""

    name: str = Field(min_length=1)
    date: str | None = None
    licence: str = Field(min_length=1)


class NearestFacility(ContractModel):
    """Nearest facility summary for a zone."""

    name: str = Field(min_length=1)
    type: str = Field(min_length=1)
    route_distance_m: float = Field(ge=0)


class Zone(ContractModel):
    """Deterministic zone metrics and explanatory rationale."""

    zone_id: str = Field(min_length=1)
    geometry: PolygonGeometry
    n_buildings_assessed: int = Field(ge=0)
    damage_index: UnitInterval
    population_est: int = Field(ge=0)
    population_norm: UnitInterval
    flood_fraction: UnitInterval
    blocked_edge_fraction: UnitInterval
    detour_ratio: float = Field(ge=0)
    reachable_by_road: bool
    access_penalty: UnitInterval
    severity_score: UnitInterval
    priority_rank: int = Field(ge=1)
    road_status: RoadStatus
    evidence_flags: list[str]
    nearest_facilities: list[NearestFacility]
    rationale: str

    @model_validator(mode="after")
    def road_status_matches_metrics(self) -> "Zone":
        """Keep the road label consistent with reachability and blocked edges."""
        if not self.reachable_by_road:
            expected = RoadStatus.BLOCKED
        elif self.blocked_edge_fraction > 0:
            expected = RoadStatus.PARTIALLY_BLOCKED
        else:
            expected = RoadStatus.OPEN
        if self.road_status is not expected:
            raise ValueError("road_status does not match reachability and blocked_edge_fraction")
        return self


class RoutePoint(ContractModel):
    """WGS84 origin or destination for a response route."""

    lat: Latitude
    lon: Longitude


class Route(ContractModel):
    """Route geometry and ETA metadata."""

    origin: RoutePoint
    destination: RoutePoint
    status: RouteStatus
    distance_m: float | None = Field(default=None, ge=0)
    eta_s: float | None = Field(default=None, ge=0)
    geometry: LineStringGeometry | None = None
    avoids_blocked_edges: bool
    blocked_edges_removed: int = Field(ge=0)
    computed_by: str = Field(min_length=1)
    eta_source: EtaSource
    google_maps_url: HttpUrl | None = None

    @model_validator(mode="after")
    def no_path_has_no_route_metrics(self) -> "Route":
        """Require missing route measures when no road path exists."""
        if self.status is RouteStatus.NO_ROAD_PATH:
            if self.distance_m is not None or self.eta_s is not None or self.geometry is not None:
                raise ValueError("no_road_path routes require null distance, ETA, and geometry")
            if self.eta_source is not EtaSource.NONE:
                raise ValueError("no_road_path routes require eta_source=none")
        elif self.distance_m is None or self.eta_s is None or self.geometry is None:
            raise ValueError("successful routes require distance, ETA, and geometry")
        return self


class Allocation(ContractModel):
    """Resource quantity assigned to a zone."""

    resource_type: ResourceType
    quantity: int = Field(gt=0)
    origin: str = Field(min_length=1)
    reason: str


class ResponsePlan(ContractModel):
    """Proposed resource allocation and route for one zone."""

    zone_id: str = Field(min_length=1)
    allocations: list[Allocation]
    route: Route
    explanation: str
    llm_used: bool


class TraceEntry(ContractModel):
    """One visible workflow trace record."""

    agent: str = Field(min_length=1)
    step: str = Field(min_length=1)
    reasoning: str
    tools_called: list[str]
    llm_used: bool
    timestamp: datetime


class Versions(ContractModel):
    """Versions of the components that produced a result."""

    api: str = Field(min_length=1)
    model: str = Field(min_length=1)
    llm: str = Field(min_length=1)


class GeorefEvaluation(ContractModel):
    """Measured georeferencing error summary against control points."""

    synthetic: Literal[False]
    sample_count: int = Field(ge=20)
    mean_error_m: float = Field(ge=0)
    rmse_m: float = Field(ge=0)
    max_error_m: float = Field(ge=0)
    per_source_mean_error_m: dict[str, float]
    target_m: float = Field(default=10, gt=0)
    passed: bool

    @model_validator(mode="after")
    def pass_flag_matches_target(self) -> "GeorefEvaluation":
        """Keep the 10 m mean-error decision consistent with reported values."""
        if self.passed != (self.mean_error_m <= self.target_m):
            raise ValueError("passed must indicate whether mean_error_m meets target_m")
        return self


class EdgeBenchmark(ContractModel):
    """Real browser benchmark results; unknown measurements stay null."""

    model: str
    format: Literal["int8_tflite"]
    runtime: Literal["litertjs"]
    accelerator: Literal["webgpu", "wasm"]
    device: str
    latency_ms: float | None = Field(default=None, ge=0)
    fps: float | None = Field(default=None, ge=0)
    size_mb: float | None = Field(default=None, ge=0)
    map_fp32: float | None = Field(default=None, ge=0, le=1)
    map_int8: float | None = Field(default=None, ge=0, le=1)


class ResultEnvelope(ContractModel):
    """Top-level API response shared by demo and live jobs."""

    job_id: str = Field(min_length=1)
    scenario_id: str = Field(min_length=1)
    synthetic: bool
    status: JobState
    sources: list[SourceRecord]
    detections_geojson: FeatureCollection
    zones: list[Zone]
    plans: list[ResponsePlan]
    trace: list[TraceEntry]
    georef_eval: GeorefEvaluation | None = None
    edge_benchmark: EdgeBenchmark | None = None
    versions: Versions
