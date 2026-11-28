from typing import Literal
from pydantic import BaseModel


class IncidentCreate(BaseModel):
    lat: float
    lng: float
    type: Literal["cardiac_arrest", "road_trauma"]
    notes: str = ""
    auto_accept: bool = False  # demo mode: volunteers accept automatically


class LocationUpdate(BaseModel):
    lat: float
    lng: float


class AcceptRequest(BaseModel):
    volunteer_id: str


class CongestionZone(BaseModel):
    lat: float
    lng: float
    radius_m: int = 300
    delay_factor: float = 2.5  # route through this zone is treated as 2.5x slower
