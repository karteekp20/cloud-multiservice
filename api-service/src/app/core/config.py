"""API Gateway Configuration"""

from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """API Gateway settings"""
    
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    SECRET_KEY: str = Field(default="change-me-in-production")
    
    SERVER_NAME: str = Field(default="api-gateway")
    SERVER_PORT: int = Field(default=8000)
    SERVER_WORKERS: int = Field(default=4)
    
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )
    ALLOWED_HOSTS: List[str] = Field(
        default=["localhost", "127.0.0.1"]
    )
    
    # Service URLs
    ACCOUNT_SERVICE_URL: str = Field(default="http://account-service:8001")
    AUTH_SERVICE_URL: str = Field(default="http://auth-service:8002")
    NOTIFICATION_SERVICE_URL: str = Field(default="http://notification-service:8003")
    
    # Observability
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="json")
    CORRELATION_ID_HEADER: str = Field(default="X-Correlation-ID")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
