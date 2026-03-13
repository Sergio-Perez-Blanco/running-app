from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Any

from app.auth import get_current_user
from app.database import get_db
from app.fitbit_service import (
    build_fitbit_authorize_url,
    exchange_fitbit_code,
    fitbit_is_configured,
    get_valid_fitbit_connection,
    sync_fitbit_running_pace,
    upsert_fitbit_connection,
)
from app.models import FitbitConnection, StravaConnection, User
from app.strava_service import (
    build_strava_authorize_url,
    exchange_strava_code,
    get_strava_dashboard,
    get_valid_strava_connection,
    strava_is_configured,
    sync_strava_running_pace,
    upsert_strava_connection,
)

router = APIRouter(prefix="/api/integrations", tags=["integrations"])


class FitbitCallbackRequest(BaseModel):
    code: str
    redirect_uri: str | None = None


class StravaCallbackRequest(BaseModel):
    code: str


class PersonalPaceStatusResponse(BaseModel):
    source: str | None
    average_pace_min_per_km: float | None


def _to_float_or_none(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


@router.get("/fitbit/connect")
def fitbit_connect_url(
    redirect_uri: str | None = Query(None),
    state: str | None = Query(None),
    current_user: User = Depends(get_current_user),
):
    _ = current_user

    if not fitbit_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Fitbit integration is not configured",
        )

    return {"authorize_url": build_fitbit_authorize_url(redirect_uri, state)}


@router.post("/fitbit/callback")
async def fitbit_callback(
    payload: FitbitCallbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not fitbit_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Fitbit integration is not configured",
        )

    try:
        token_payload = await exchange_fitbit_code(payload.code, payload.redirect_uri)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to exchange Fitbit authorization code",
        )

    connection = upsert_fitbit_connection(db, current_user, token_payload)
    sync_result = await sync_fitbit_running_pace(db, current_user)

    return {
        "connected": True,
        "fitbit_user_id": connection.fitbit_user_id,
        "average_pace_min_per_km": sync_result.get("average_pace_min_per_km"),
        "run_count": sync_result.get("run_count"),
    }


@router.post("/fitbit/sync")
async def fitbit_sync(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await sync_fitbit_running_pace(db, current_user)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to sync Fitbit activities",
        )


@router.get("/fitbit/status")
async def fitbit_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connection = await get_valid_fitbit_connection(db, current_user)
    if connection is None:
        return {
            "connected": False,
            "average_pace_min_per_km": None,
            "last_sync_at": None,
        }

    return {
        "connected": True,
        "average_pace_min_per_km": connection.average_run_pace_min_per_km,
        "last_sync_at": connection.last_sync_at,
    }


@router.delete("/fitbit/disconnect")
def fitbit_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connection = db.query(FitbitConnection).filter(FitbitConnection.user_id == current_user.id).first()
    if connection:
        db.delete(connection)
        db.commit()
    return {"connected": False}


@router.get("/strava/connect")
def strava_connect_url(
    redirect_uri: str | None = Query(None),
    state: str | None = Query(None),
    current_user: User = Depends(get_current_user),
):
    _ = current_user

    if not strava_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Strava integration is not configured",
        )

    return {"authorize_url": build_strava_authorize_url(redirect_uri, state)}


@router.post("/strava/callback")
async def strava_callback(
    payload: StravaCallbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not strava_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Strava integration is not configured",
        )

    try:
        token_payload = await exchange_strava_code(payload.code)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to exchange Strava authorization code",
        )

    connection = upsert_strava_connection(db, current_user, token_payload)
    sync_result = await sync_strava_running_pace(db, current_user)

    return {
        "connected": True,
        "strava_athlete_id": connection.strava_athlete_id,
        "average_pace_min_per_km": sync_result.get("average_pace_min_per_km"),
        "run_count": sync_result.get("run_count"),
    }


@router.post("/strava/sync")
async def strava_sync(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await sync_strava_running_pace(db, current_user)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to sync Strava activities",
        )


@router.get("/strava/status")
async def strava_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connection = await get_valid_strava_connection(db, current_user)
    if connection is None:
        return {
            "connected": False,
            "average_pace_min_per_km": None,
            "last_sync_at": None,
        }

    return {
        "connected": True,
        "average_pace_min_per_km": connection.average_run_pace_min_per_km,
        "last_sync_at": connection.last_sync_at,
    }


@router.delete("/strava/disconnect")
def strava_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connection = db.query(StravaConnection).filter(StravaConnection.user_id == current_user.id).first()
    if connection:
        db.delete(connection)
        db.commit()
    return {"connected": False}


@router.get("/strava/dashboard")
async def strava_dashboard(
    days_back: int = Query(56, ge=14, le=180),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await get_strava_dashboard(db, current_user, days_back=days_back)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to load Strava dashboard",
        )


@router.get("/pace/status", response_model=PersonalPaceStatusResponse)
async def personal_pace_status(
    preferred_source: str = Query("auto", pattern="^(auto|fitbit|strava)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fitbit_connection = await get_valid_fitbit_connection(db, current_user)
    strava_connection = await get_valid_strava_connection(db, current_user)

    fitbit_pace = _to_float_or_none(getattr(fitbit_connection, "average_run_pace_min_per_km", None))
    strava_pace = _to_float_or_none(getattr(strava_connection, "average_run_pace_min_per_km", None))

    if preferred_source == "fitbit":
        return {"source": "fitbit" if fitbit_pace is not None else None, "average_pace_min_per_km": fitbit_pace}
    if preferred_source == "strava":
        return {"source": "strava" if strava_pace is not None else None, "average_pace_min_per_km": strava_pace}

    if strava_pace is not None:
        return {"source": "strava", "average_pace_min_per_km": strava_pace}
    if fitbit_pace is not None:
        return {"source": "fitbit", "average_pace_min_per_km": fitbit_pace}
    return {"source": None, "average_pace_min_per_km": None}
