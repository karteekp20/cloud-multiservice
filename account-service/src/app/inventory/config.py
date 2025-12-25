"""Inventory Service Configuration

Separate configuration for inventory module with environment variables and settings.
"""

from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import List
from functools import lru_cache


class InventorySettings(BaseSettings):
    """Inventory service configuration"""
    
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"  # Ignore extra environment variables
    )
    
    # Discovery Settings
    INVENTORY_AUTO_DISCOVER: bool = True
    INVENTORY_DEFAULT_REGIONS: str = "us-east-1,us-west-2,eu-west-1"
    INVENTORY_DISCOVERY_TIMEOUT_SECONDS: int = 300
    INVENTORY_MAX_WORKERS: int = 5
    
    # Scanning Settings
    VULNERABILITY_AUTO_SCAN: bool = True
    VULNERABILITY_SCAN_INTERVAL_DAYS: int = 7
    VULNERABILITY_SCAN_TIMEOUT_SECONDS: int = 600
    VULNERABILITY_MAX_WORKERS: int = 3
    
    # Cache Settings
    INVENTORY_CACHE_TTL_SECONDS: int = 300  # 5 minutes
    ENABLE_INVENTORY_CACHE: bool = True
    CACHE_MAX_SIZE: int = 1000
    
    # Performance Settings
    BULK_INSERT_BATCH_SIZE: int = 500
    CONNECTION_POOL_SIZE: int = 10
    QUERY_TIMEOUT_SECONDS: int = 30
    
    # Retention Settings
    INVENTORY_RETENTION_DAYS: int = 90
    SCAN_RESULTS_RETENTION_DAYS: int = 365
    VULNERABILITY_RETENTION_DAYS: int = 180
    
    # Logging
    INVENTORY_LOG_LEVEL: str = "INFO"
    ENABLE_PERFORMANCE_LOGGING: bool = True
    
    @property
    def inventory_regions(self) -> List[str]:
        """Parse regions from string"""
        return [r.strip() for r in self.INVENTORY_DEFAULT_REGIONS.split(',')]
    
    @property
    def max_concurrent_tasks(self) -> int:
        """Get max concurrent tasks"""
        return max(self.INVENTORY_MAX_WORKERS, 1)


@lru_cache()
def get_inventory_settings() -> InventorySettings:
    """Get singleton inventory settings"""
    return InventorySettings()
