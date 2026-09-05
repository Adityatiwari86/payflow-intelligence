"""PayFlow Intelligence - Application Configuration.

Settings loaded from environment variables with sensible defaults for MVP.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings using Pydantic settings management."""

    # API Settings
    PROJECT_NAME: str = "PayFlow Intelligence"
    API_V1_STR: str = "/api/v1"
    BACKEND_CORS_ORIGINS: list = ["*"]

    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql://payflow:payflow@localhost:5432/payflow"
    )
    POSTGRES_DB: str = "payflow"
    POSTGRES_USER: str = "payflow"
    POSTGRES_PASSWORD: str = "payflow"
    POSTGRES_HOST: str = "localhost"

    # Redis Settings
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security Settings
    SECRET_KEY: str = "payflow-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days

    # Payment Simulation Settings
    PAYMENT_SIMULATION_DELAY: int = 2  # seconds

    # AI Settings
    OPENAI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o"

    # Offer Constants
    OFFER_PERCENTAGE: str = "percentage"
    OFFER_FIXED: str = "fixed"
    OFFER_CASHBACK: str = "cashback"
    OFFER_FREE_SHIPPING: str = "free_shipping"
    OFFER_LOYALTY: str = "loyalty"

    # Reconciliation Constants
    RECONCILED: str = "reconciled"
    UNRESOLVED: str = "unresolved"
    EXPLAINED: str = "explained"
    INVESTIGATION_REQUIRED: str = "investigation_required"

    # AI Safety Constants
    CONFIDENCE_THRESHOLD: float = 0.5
    HUMAN_REVIEW_REQUIRED: str = "human_review"

    # Application Settings
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


# Create settings instance
settings = Settings()

# Convenience exports
DATABASE_URL = settings.DATABASE_URL
REDIS_URL = settings.REDIS_URL
SECRET_KEY = settings.SECRET_KEY
DEBUG = settings.DEBUG
