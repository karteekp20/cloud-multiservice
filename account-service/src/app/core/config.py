"""Account Service Configuration"""

from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator, ConfigDict


class Settings(BaseSettings):
    """Account Service settings"""
    
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        json_schema_extra={"parse_env_var": True},
        extra="ignore"  # Ignore extra environment variables
    )
    
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    SECRET_KEY: str = Field(default="change-me-in-production")
    
    SERVER_NAME: str = Field(default="account-service")
    SERVER_PORT: int = Field(default=8001)
    SERVER_WORKERS: int = Field(default=4)
    
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )
    ALLOWED_HOSTS: List[str] = Field(
        default=["localhost", "127.0.0.1"]
    )
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v if isinstance(v, list) else []
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:password@postgres:5432/cloud_db"
    )
    DATABASE_POOL_SIZE: int = Field(default=20)
    DATABASE_ECHO: bool = Field(default=False)
    
    # Redis
    REDIS_URL: str = Field(default="redis://redis:6379/0")
    REDIS_POOL_SIZE: int = Field(default=10)
    
    # Observability
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FORMAT: str = Field(default="json")
    CORRELATION_ID_HEADER: str = Field(default="X-Correlation-ID")
    
    # AWS Configuration
    AWS_ACCOUNT_ID: str = Field(default="123456789012", description="Your AWS account ID")
    AWS_REGION: str = Field(default="us-east-1", description="Default AWS region")
    AWS_ACCESS_KEY_ID: str = Field(default="", description="AWS access key (leave empty for IAM role)")
    AWS_SECRET_ACCESS_KEY: str = Field(default="", description="AWS secret key (leave empty for IAM role)")
    CF_TEMPLATE_BUCKET: str = Field(default="cloud-account-onboarding-templates", description="S3 bucket for CloudFormation templates")
    
    # Azure Configuration
    AZURE_CLIENT_ID: str = Field(default="", description="Azure app client ID")
    AZURE_CLIENT_SECRET: str = Field(default="", description="Azure app client secret")
    AZURE_TENANT_ID: str = Field(default="", description="Azure tenant ID")
    
    # GCP Configuration
    GCP_PROJECT_ID: str = Field(default="", description="GCP project ID")
    GCP_CREDENTIALS_PATH: str = Field(default="", description="Path to GCP credentials JSON")
    
    # Security
    ENCRYPTION_KEY: str = Field(default="change-me-in-production", description="Key for encrypting secrets")
    
    # Verification Timeout Configuration
    VERIFICATION_TIMEOUT_DAYS: int = Field(
        default=1,
        description="Number of days to wait for verification before marking as expired"
    )
    VERIFICATION_TIMEOUT_ENABLED: bool = Field(
        default=True,
        description="Enable automatic expiration of stale verification requests"
    )
    BACKGROUND_JOB_INTERVAL_SECONDS: int = Field(
        default=30,
        description="Interval in seconds to run background verification timeout job (default: 1 hour)"
    )
    MAX_VERIFICATION_ATTEMPTS: int = Field(
        default=1,
        description="Maximum number of verification attempts allowed before marking as failed"
    )
    
    # Inventory Configuration
    INVENTORY_CACHE_TTL: int = Field(
        default=300,
        description="Cache time-to-live in seconds for inventory resources"
    )
    INVENTORY_BATCH_SIZE: int = Field(
        default=100,
        description="Batch size for bulk database inserts"
    )
    INVENTORY_WORKERS: int = Field(
        default=4,
        description="Number of worker threads for inventory discovery"
    )
    INVENTORY_MAX_CONCURRENT_REQUESTS: int = Field(
        default=10,
        description="Maximum concurrent cloud API requests"
    )

settings = Settings()
