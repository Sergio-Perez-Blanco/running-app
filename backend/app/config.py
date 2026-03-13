from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "RunaRoute"
    SECRET_KEY: str = "runaroute-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    DATABASE_URL: str = "sqlite:///./runaroute.db"
    
    ORS_API_KEY: str = ""
    OPENTOPO_API_URL: str = "https://api.opentopodata.org/v1/srtm90m"
    DEFAULT_RUNNING_PACE_MIN_PER_KM: float = 6.0
    
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    FITBIT_CLIENT_ID: str = ""
    FITBIT_CLIENT_SECRET: str = ""
    FITBIT_REDIRECT_URI: str = "http://localhost:5173/fitbit/callback"
    STRAVA_CLIENT_ID: str = ""
    STRAVA_CLIENT_SECRET: str = ""
    STRAVA_REDIRECT_URI: str = "http://localhost:5173/strava/callback"

    class Config:
        env_file = ".env"


settings = Settings()
