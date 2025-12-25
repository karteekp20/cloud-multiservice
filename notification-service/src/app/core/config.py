"""Notification Service Configuration"""

from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Notification Service settings"""
    
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    SECRET_KEY: str = Field(default="change-me-in-production")
    
    SERVER_NAME: str = Field(default="notification-service")
    SERVER_PORT: int = Field(default=8003)
    SERVER_WORKERS: int = Field(default=4)
    
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )
    ALLOWED_HOSTS: List[str] = Field(
        default=["localhost", "127.0.0.1"]
    )
    
    # Redis
    REDIS_URL: str = Field(default="redis://redis:6379/0")
    REDIS_POOL_SIZE: int = Field(default=10)
    
    # Email
    SMTP_HOST: str = Field(default="localhost")
    SMTP_PORT: int = Field(default=587)
    SMTP_USER: str = Field(default="user@example.com")
    SMTP_PASSWORD: str = Field(default="password")
    SMTP_FROM: str = Field(default="noreply@example.com")
    
    # Slack
    SLACK_WEBHOOK_URL: str = Field(default="")
    
    # Observability
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="json")
    CORRELATION_ID_HEADER: str = Field(default="X-Correlation-ID")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
