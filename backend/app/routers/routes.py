from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User, SavedRoute
from app.schemas import RouteResponse, SavedRouteCreate, SavedRouteResponse
from app.auth import get_current_user
from app.routes_service import generate_routes

router = APIRouter(prefix="/api/routes", tags=["routes"])


@router.get("/generate", response_model=List[RouteResponse])
async def generate_routes_endpoint(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    distance: int = Query(10, ge=1, le=50, description="Distance in km")
):
    routes = await generate_routes(lat, lng, distance)
    return routes


@router.post("/saved", response_model=SavedRouteResponse)
def save_route(
    route_data: SavedRouteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    saved_route = SavedRoute(
        user_id=current_user.id,
        name=route_data.name,
        distance_km=route_data.distance_km,
        elevation_m=route_data.elevation_m,
        duration_min=route_data.duration_min,
        difficulty=route_data.difficulty,
        geometry=route_data.geometry,
        gpx_data=route_data.gpx_data
    )
    db.add(saved_route)
    db.commit()
    db.refresh(saved_route)
    return saved_route


@router.get("/saved", response_model=List[SavedRouteResponse])
def get_saved_routes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    routes = db.query(SavedRoute).filter(
        SavedRoute.user_id == current_user.id
    ).order_by(SavedRoute.created_at.desc()).all()
    return routes


@router.delete("/saved/{route_id}")
def delete_saved_route(
    route_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    route = db.query(SavedRoute).filter(
        SavedRoute.id == route_id,
        SavedRoute.user_id == current_user.id
    ).first()
    
    if not route:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Route not found"
        )
    
    db.delete(route)
    db.commit()
    return {"deleted": True}
