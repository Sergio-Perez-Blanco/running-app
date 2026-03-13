from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Any, List

from app.database import get_db
from app.models import User, SavedRoute
from app.schemas import RouteResponse, SavedRouteCreate, SavedRouteResponse
from app.auth import get_current_user, get_current_user_optional
from app.fitbit_service import get_valid_fitbit_connection
from app.strava_service import get_valid_strava_connection
from app.routes_service import generate_routes

router = APIRouter(prefix="/api/routes", tags=["routes"])


def _to_float_or_none(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


@router.get("/generate", response_model=List[RouteResponse])
async def generate_routes_endpoint(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    distance: int = Query(10, ge=1, le=50, description="Distance in km"),
    pace_min_per_km: float | None = Query(
        None,
        ge=3.0,
        le=12.0,
        description="Expected running pace (min/km)",
    ),
    use_personal_pace: bool = Query(False, description="Use average pace from connected integrations"),
    pace_source: str = Query("auto", pattern="^(auto|fitbit|strava)$", description="Pace source preference"),
    use_fitbit_pace: bool = Query(False, description="Deprecated: use Fitbit average running pace"),
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    effective_pace = pace_min_per_km

    should_use_personal_pace = use_personal_pace or use_fitbit_pace

    if should_use_personal_pace:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required to use personal pace",
            )

        fitbit_connection = await get_valid_fitbit_connection(db, current_user)
        strava_connection = await get_valid_strava_connection(db, current_user)

        fitbit_pace = _to_float_or_none(getattr(fitbit_connection, "average_run_pace_min_per_km", None))
        strava_pace = _to_float_or_none(getattr(strava_connection, "average_run_pace_min_per_km", None))

        if pace_source == "fitbit" and fitbit_pace:
            effective_pace = fitbit_pace
        elif pace_source == "strava" and strava_pace:
            effective_pace = strava_pace
        elif pace_source == "auto":
            effective_pace = strava_pace or fitbit_pace or effective_pace

    routes = await generate_routes(lat, lng, distance, effective_pace)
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
