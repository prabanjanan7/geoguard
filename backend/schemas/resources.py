"""Resource inventory input contracts."""

from typing import Annotated

from pydantic import Field

from .common import ContractModel, ResourceType, VehicleClass
from .geojson import Latitude, Longitude


class ResourceOrigin(ContractModel):
    """Named WGS84 depot or staging location."""

    name: str = Field(min_length=1)
    lat: Latitude
    lon: Longitude


class ResourceInventory(ContractModel):
    """Available response resources at one origin."""

    resource_id: str = Field(min_length=1)
    resource_type: ResourceType
    quantity_available: int = Field(ge=0)
    origin: ResourceOrigin
    vehicle_class: VehicleClass
    capacity_per_unit: int = Field(gt=0)


class ResourceInventoryBatch(ContractModel):
    """Synthetic provenance wrapper for an inventory fixture or batch."""

    synthetic: bool
    resources: Annotated[list[ResourceInventory], Field(min_length=1)]
