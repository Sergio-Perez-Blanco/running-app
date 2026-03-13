import base64
from datetime import datetime, timedelta, timezone
from typing import Any, cast
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import FitbitConnection, User

FITBIT_AUTHORIZE_URL = "https://www.fitbit.com/oauth2/authorize"
FITBIT_TOKEN_URL = "https://api.fitbit.com/oauth2/token"
FITBIT_ACTIVITIES_URL = "https://api.fitbit.com/1/user/-/activities/list.json"
RUN_ACTIVITY_TYPE_ID = 90009


def _fitbit_basic_auth_header() -> str:
    raw = f"{settings.FITBIT_CLIENT_ID}:{settings.FITBIT_CLIENT_SECRET}".encode("utf-8")
    return f"Basic {base64.b64encode(raw).decode('utf-8')}"


def build_fitbit_authorize_url(redirect_uri: str | None = None, state: str | None = None) -> str:
    final_redirect_uri = redirect_uri or settings.FITBIT_REDIRECT_URI
    params = {
        "response_type": "code",
        "client_id": settings.FITBIT_CLIENT_ID,
        "redirect_uri": final_redirect_uri,
        "scope": "activity profile heartrate",
        "expires_in": "604800",
    }
    if state:
        params["state"] = state

    return f"{FITBIT_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_fitbit_code(code: str, redirect_uri: str | None = None) -> dict:
    final_redirect_uri = redirect_uri or settings.FITBIT_REDIRECT_URI

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            FITBIT_TOKEN_URL,
            headers={
                "Authorization": _fitbit_basic_auth_header(),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "client_id": settings.FITBIT_CLIENT_ID,
                "grant_type": "authorization_code",
                "redirect_uri": final_redirect_uri,
                "code": code,
            },
        )

    response.raise_for_status()
    return response.json()


async def refresh_fitbit_token(connection: FitbitConnection) -> dict:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            FITBIT_TOKEN_URL,
            headers={
                "Authorization": _fitbit_basic_auth_header(),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "grant_type": "refresh_token",
                "refresh_token": connection.refresh_token,
            },
        )

    response.raise_for_status()
    return response.json()


def upsert_fitbit_connection(db: Session, user: User, token_payload: dict) -> FitbitConnection:
    expires_in = int(token_payload.get("expires_in", 3600))
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    connection = db.query(FitbitConnection).filter(FitbitConnection.user_id == user.id).first()
    if connection is None:
        connection = FitbitConnection(user_id=user.id)
        db.add(connection)

    conn = cast(Any, connection)
    conn.fitbit_user_id = token_payload.get("user_id")
    conn.access_token = token_payload.get("access_token")
    conn.refresh_token = token_payload.get("refresh_token")
    conn.token_expires_at = expires_at
    conn.scope = token_payload.get("scope")

    db.commit()
    db.refresh(connection)
    return connection


async def get_valid_fitbit_connection(db: Session, user: User) -> FitbitConnection | None:
    connection = db.query(FitbitConnection).filter(FitbitConnection.user_id == user.id).first()
    if connection is None:
        return None

    now_utc = datetime.now(timezone.utc)
    expires_at_raw = getattr(connection, "token_expires_at", None)
    if not isinstance(expires_at_raw, datetime):
        return connection
    expires_at = expires_at_raw if expires_at_raw.tzinfo else expires_at_raw.replace(tzinfo=timezone.utc)

    if expires_at > now_utc + timedelta(seconds=60):
        return connection

    refreshed = await refresh_fitbit_token(connection)
    return upsert_fitbit_connection(db, user, refreshed)


async def sync_fitbit_running_pace(db: Session, user: User, days_back: int = 60) -> dict:
    connection = await get_valid_fitbit_connection(db, user)
    if connection is None:
        return {
            "connected": False,
            "average_pace_min_per_km": None,
            "run_count": 0,
        }

    after_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).date().isoformat()
    pace_values = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            FITBIT_ACTIVITIES_URL,
            headers={"Authorization": f"Bearer {connection.access_token}"},
            params={
                "afterDate": after_date,
                "sort": "desc",
                "offset": 0,
                "limit": 50,
            },
        )

    response.raise_for_status()
    data = response.json()
    activities = data.get("activities", [])

    for activity in activities:
        if activity.get("activityTypeId") != RUN_ACTIVITY_TYPE_ID:
            continue

        distance = float(activity.get("distance", 0) or 0)
        duration_ms = float(activity.get("duration", 0) or 0)
        if distance <= 0 or duration_ms <= 0:
            continue

        duration_min = duration_ms / 60000
        pace = duration_min / distance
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


def fitbit_is_configured() -> bool:
    return bool(settings.FITBIT_CLIENT_ID and settings.FITBIT_CLIENT_SECRET)
