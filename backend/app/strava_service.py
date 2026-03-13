from datetime import datetime, timedelta, timezone
from typing import Any, cast
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import StravaConnection, User

STRAVA_AUTHORIZE_URL = "https://www.strava.com/oauth/authorize"
STRAVA_TOKEN_URL = "https://www.strava.com/oauth/token"
STRAVA_ACTIVITIES_URL = "https://www.strava.com/api/v3/athlete/activities"


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_strava_authorize_url(redirect_uri: str | None = None, state: str | None = None) -> str:
    final_redirect_uri = redirect_uri or settings.STRAVA_REDIRECT_URI
    params = {
        "client_id": settings.STRAVA_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": final_redirect_uri,
        "approval_prompt": "auto",
        "scope": "read,activity:read_all",
    }
    if state:
        params["state"] = state
    return f"{STRAVA_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_strava_code(code: str) -> dict:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            STRAVA_TOKEN_URL,
            data={
                "client_id": settings.STRAVA_CLIENT_ID,
                "client_secret": settings.STRAVA_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
            },
        )
    response.raise_for_status()
    return response.json()


async def refresh_strava_token(connection: StravaConnection) -> dict:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            STRAVA_TOKEN_URL,
            data={
                "client_id": settings.STRAVA_CLIENT_ID,
                "client_secret": settings.STRAVA_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": connection.refresh_token,
            },
        )
    response.raise_for_status()
    return response.json()


def upsert_strava_connection(db: Session, user: User, token_payload: dict) -> StravaConnection:
    expires_at_unix = int(token_payload.get("expires_at", 0))
    expires_at = datetime.fromtimestamp(expires_at_unix, tz=timezone.utc) if expires_at_unix else datetime.now(timezone.utc)

    connection = db.query(StravaConnection).filter(StravaConnection.user_id == user.id).first()
    if connection is None:
        connection = StravaConnection(user_id=user.id)
        db.add(connection)

    athlete = token_payload.get("athlete") or {}
    conn = cast(Any, connection)
    athlete_id = athlete.get("id")
    if athlete_id:
        conn.strava_athlete_id = str(athlete_id)
    conn.access_token = token_payload.get("access_token")
    conn.refresh_token = token_payload.get("refresh_token")
    conn.token_expires_at = expires_at
    conn.scope = token_payload.get("scope")

    db.commit()
    db.refresh(connection)
    return connection


async def get_valid_strava_connection(db: Session, user: User) -> StravaConnection | None:
    connection = db.query(StravaConnection).filter(StravaConnection.user_id == user.id).first()
    if connection is None:
        return None

    now_utc = datetime.now(timezone.utc)
    expires_at_raw = getattr(connection, "token_expires_at", None)
    if not isinstance(expires_at_raw, datetime):
        return connection
    expires_at = expires_at_raw if expires_at_raw.tzinfo else expires_at_raw.replace(tzinfo=timezone.utc)

    if expires_at > now_utc + timedelta(seconds=60):
        return connection

    refreshed = await refresh_strava_token(connection)
    return upsert_strava_connection(db, user, refreshed)


async def sync_strava_running_pace(db: Session, user: User, days_back: int = 60) -> dict:
    connection = await get_valid_strava_connection(db, user)
    if connection is None:
        return {
            "connected": False,
            "average_pace_min_per_km": None,
            "run_count": 0,
        }

    after_epoch = int((datetime.now(timezone.utc) - timedelta(days=days_back)).timestamp())
    pace_values = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            STRAVA_ACTIVITIES_URL,
            headers={"Authorization": f"Bearer {connection.access_token}"},
            params={
                "after": after_epoch,
                "per_page": 50,
                "page": 1,
            },
        )
    response.raise_for_status()
    activities = response.json()

    for activity in activities:
        if activity.get("type") != "Run":
            continue

        distance_m = float(activity.get("distance", 0) or 0)
        moving_time_s = float(activity.get("moving_time", 0) or 0)
        if distance_m <= 0 or moving_time_s <= 0:
            continue

        distance_km = distance_m / 1000
        duration_min = moving_time_s / 60
        pace = duration_min / distance_km
        if 3.0 <= pace <= 12.0:
            pace_values.append(pace)

    average_pace = None
    if pace_values:
        average_pace = round(sum(pace_values) / len(pace_values), 2)

    conn = cast(Any, connection)
    conn.average_run_pace_min_per_km = average_pace
    conn.last_sync_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(connection)

    return {
        "connected": True,
        "average_pace_min_per_km": average_pace,
        "run_count": len(pace_values),
        "last_sync_at": connection.last_sync_at,
    }


def strava_is_configured() -> bool:
    return bool(settings.STRAVA_CLIENT_ID and settings.STRAVA_CLIENT_SECRET)


async def get_strava_dashboard(db: Session, user: User, days_back: int = 56) -> dict:
    connection = await get_valid_strava_connection(db, user)
    if connection is None:
        return {
            "connected": False,
            "summary": None,
            "weekly_distance": [],
            "pace_trend": [],
            "recent_runs": [],
        }

    after_epoch = int((datetime.now(timezone.utc) - timedelta(days=days_back)).timestamp())

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            STRAVA_ACTIVITIES_URL,
            headers={"Authorization": f"Bearer {connection.access_token}"},
            params={
                "after": after_epoch,
                "per_page": 100,
                "page": 1,
            },
        )

    response.raise_for_status()
    activities = response.json()
    runs = [a for a in activities if a.get("type") == "Run"]

    total_distance_m = 0.0
    total_moving_time_s = 0.0
    total_elevation_m = 0.0

    weekly_map: dict[str, float] = {}
    pace_trend = []
    recent_runs = []

    now = datetime.now(timezone.utc)
    monday_this_week = now - timedelta(days=now.weekday())
    for i in range(8):
        start = (monday_this_week - timedelta(days=i * 7)).date()
        weekly_map[start.isoformat()] = 0.0

    for run in runs:
        distance_m = _safe_float(run.get("distance"))
        moving_time_s = _safe_float(run.get("moving_time"))
        elevation_m = _safe_float(run.get("total_elevation_gain"))

        if distance_m <= 0 or moving_time_s <= 0:
            continue

        total_distance_m += distance_m
        total_moving_time_s += moving_time_s
        total_elevation_m += elevation_m

        distance_km = distance_m / 1000
        moving_time_min = moving_time_s / 60
        pace = moving_time_min / distance_km

        start_date = run.get("start_date") or run.get("start_date_local")
        date_label = "N/D"
        date_key = None
        if isinstance(start_date, str):
            try:
                date_obj = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
                date_label = date_obj.date().isoformat()
                monday = (date_obj - timedelta(days=date_obj.weekday())).date().isoformat()
                date_key = monday
            except ValueError:
                date_label = start_date[:10]

        if date_key and date_key in weekly_map:
            weekly_map[date_key] += distance_km

        pace_trend.append({
            "date": date_label,
            "pace_min_per_km": round(pace, 2),
        })

        recent_runs.append({
            "name": run.get("name") or "Run",
            "date": date_label,
            "distance_km": round(distance_km, 2),
            "moving_time_min": round(moving_time_min, 1),
            "pace_min_per_km": round(pace, 2),
            "elevation_m": round(elevation_m, 1),
        })

    weighted_pace = None
    if total_distance_m > 0 and total_moving_time_s > 0:
        weighted_pace = round((total_moving_time_s / 60) / (total_distance_m / 1000), 2)

    summary = {
        "total_runs": len(recent_runs),
        "total_distance_km": round(total_distance_m / 1000, 2),
        "total_time_min": round(total_moving_time_s / 60, 1),
        "avg_pace_min_per_km": weighted_pace,
        "avg_elevation_m": round((total_elevation_m / len(recent_runs)), 1) if recent_runs else 0.0,
    }

    weekly_distance = [
        {"week_start": week_start, "distance_km": round(distance_km, 2)}
        for week_start, distance_km in sorted(weekly_map.items())
    ]

    pace_trend = sorted(pace_trend, key=lambda x: x["date"])[-10:]
    recent_runs = sorted(recent_runs, key=lambda x: x["date"], reverse=True)[:10]

    return {
        "connected": True,
        "summary": summary,
        "weekly_distance": weekly_distance,
        "pace_trend": pace_trend,
        "recent_runs": recent_runs,
    }
