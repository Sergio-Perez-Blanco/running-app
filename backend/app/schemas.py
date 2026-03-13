from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class RouteGenerateRequest(BaseModel):
    lat: float
    lng: float
    distance: int = 10


class RouteResponse(BaseModel):
    id: str
    distance_km: float
    elevation_m: float
    duration_min: float
    difficulty: str
    geometry: str
    source: str


class SavedRouteCreate(BaseModel):
    name: str
    distance_km: float
    elevation_m: float
    duration_min: Optional[float] = None
    difficulty: str
    geometry: Optional[str] = None
    gpx_data: Optional[str] = None


class SavedRouteResponse(BaseModel):
    id: int
    name: str
    distance_km: float
    elevation_m: float
    duration_min: Optional[float]
    difficulty: str
    geometry: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
