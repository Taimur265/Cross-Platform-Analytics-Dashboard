from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Cross-Platform Analytics Dashboard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/analytics_dashboard"
    DATABASE_SYNC_URL: str = "postgresql://postgres:postgres@localhost:5432/analytics_dashboard"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # YouTube API
    YOUTUBE_API_KEY: Optional[str] = None
    YOUTUBE_CLIENT_ID: Optional[str] = None
    YOUTUBE_CLIENT_SECRET: Optional[str] = None

    # TikTok API
    TIKTOK_CLIENT_KEY: Optional[str] = None
    TIKTOK_CLIENT_SECRET: Optional[str] = None

    # OpenAI for AI insights
    OPENAI_API_KEY: Optional[str] = None

    # Data sync schedule (cron format)
    SYNC_SCHEDULE_HOURS: int = 6  # Sync every 6 hours

    # Export settings
    EXPORT_DIR: str = "/tmp/exports"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
