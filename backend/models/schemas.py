from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class CoordinatePoint(BaseModel):
    mode: Literal["NE", "LATLON"] = "NE"
    north: Optional[float] = None
    east: Optional[float] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class TargetInput(BaseModel):
    name: str = "Target 1"
    location: CoordinatePoint
    tvd: float = Field(..., gt=0)
    inclination: Optional[float] = Field(None, ge=0, le=180)
    azimuth: Optional[float] = Field(None, ge=0, lt=360)
    tolerance_radius: float = Field(5.0, ge=0)

class LateralOnlyConfig(BaseModel):
    enabled: bool = False
    lateral_length: Optional[float] = Field(None, gt=0)
    target_tvd: Optional[float] = Field(None, gt=0)
    reservoir_dip_inc: float = Field(90.0, ge=60, le=120)
    target_azimuth: Optional[float] = Field(None, ge=0, lt=360)

class DrillingConstraints(BaseModel):
    unit_system: Literal["metric", "imperial"] = "metric"
    rkb_elevation: float = 0.0
    min_kop: float = Field(150.0, ge=0)
    max_kop: Optional[float] = None
    max_dls: float = Field(3.0, gt=0)
    min_bur: float = Field(1.0, gt=0)
    station_interval: float = Field(30.0, gt=0)
    hd_mode: Literal["KNOWN", "UNKNOWN"] = "UNKNOWN"
    known_hd_to_heel: Optional[float] = Field(None, ge=0)
    simulation_budget: int = Field(500, ge=50, le=5000)

class TrajectoryDesignRequest(BaseModel):
    well_name: str = "Well-01"
    surface: CoordinatePoint = Field(default_factory=CoordinatePoint)
    targets: List[TargetInput] = Field(default_factory=list)
    lateral_only: LateralOnlyConfig = Field(default_factory=LateralOnlyConfig)
    constraints: DrillingConstraints = Field(default_factory=DrillingConstraints)
