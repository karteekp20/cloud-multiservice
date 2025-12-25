"""
Redis Cache Service
High-performance caching for dashboards, compliance results, and inventory data
"""

import json
import hashlib
from typing import Any, Optional, Callable
from datetime import timedelta
from functools import wraps

try:
    from redis.asyncio import Redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheService:
    """Redis cache service with fallback to in-memory caching"""

    def __init__(self):
        self.redis: Optional[Redis] = None
        self._memory_cache: dict = {}
        self._initialize()

    def _initialize(self):
        """Initialize Redis connection if available"""
        if not REDIS_AVAILABLE:
            logger.warning("Redis not available, using in-memory cache")
            return

        try:
            redis_url = getattr(settings, 'REDIS_URL', 'redis://localhost:6379')
            self.redis = Redis.from_url(
                redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5
            )
            logger.info("Redis cache initialized")
        except Exception as e:
            logger.error(f"Redis initialization failed: {e}. Using in-memory cache")
            self.redis = None

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if self.redis:
            try:
                value = await self.redis.get(key)
                if value:
                    return json.loads(value)
            except Exception as e:
                logger.error(f"Redis get failed: {e}")
                return self._memory_cache.get(key)
        else:
            return self._memory_cache.get(key)

        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int = 300  # 5 minutes default
    ) -> bool:
        """Set value in cache with TTL (seconds)"""
        serialized = json.dumps(value)

        if self.redis:
            try:
                await self.redis.setex(key, ttl, serialized)
                return True
            except Exception as e:
                logger.error(f"Redis set failed: {e}")
                self._memory_cache[key] = value
                return False
        else:
            self._memory_cache[key] = value
            return True

    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if self.redis:
            try:
                await self.redis.delete(key)
                return True
            except Exception as e:
                logger.error(f"Redis delete failed: {e}")

        if key in self._memory_cache:
            del self._memory_cache[key]

        return True

    async def clear_pattern(self, pattern: str) -> int:
        """Clear all keys matching pattern"""
        if self.redis:
            try:
                keys = await self.redis.keys(pattern)
                if keys:
                    return await self.redis.delete(*keys)
            except Exception as e:
                logger.error(f"Redis clear pattern failed: {e}")

        # Memory cache clear
        count = 0
        keys_to_delete = [k for k in self._memory_cache.keys() if pattern.replace('*', '') in k]
        for key in keys_to_delete:
            del self._memory_cache[key]
            count += 1

        return count

    async def close(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()


# Global cache instance
_cache_service: Optional[CacheService] = None


def get_cache() -> CacheService:
    """Get global cache service instance"""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service


# Cache key generators
class CacheKeys:
    """Cache key generators for consistent naming"""

    @staticmethod
    def dashboard_compliance(account_id: str) -> str:
        return f"dashboard:compliance:{account_id}"

    @staticmethod
    def dashboard_vulnerability(account_id: str) -> str:
        return f"dashboard:vulnerability:{account_id}"

    @staticmethod
    def inventory_summary(account_id: str) -> str:
        return f"inventory:summary:{account_id}"

    @staticmethod
    def inventory_resources(account_id: str, filters_hash: str) -> str:
        return f"inventory:resources:{account_id}:{filters_hash}"

    @staticmethod
    def compliance_assessment(account_id: str, framework: str) -> str:
        return f"compliance:assessment:{account_id}:{framework}"

    @staticmethod
    def account_metrics(account_id: str) -> str:
        return f"metrics:account:{account_id}"


def cache_result(
    key_generator: Callable,
    ttl: int = 300
):
    """
    Decorator to cache function results

    Args:
        key_generator: Function that generates cache key from args
        ttl: Time to live in seconds

    Example:
        @cache_result(
            key_generator=lambda account_id: f"dashboard:{account_id}",
            ttl=300
        )
        async def get_dashboard(account_id: str):
            return expensive_computation(account_id)
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache()

            # Generate cache key
            cache_key = key_generator(*args, **kwargs)

            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit: {cache_key}")
                return cached_value

            # Cache miss - execute function
            logger.debug(f"Cache miss: {cache_key}")
            result = await func(*args, **kwargs)

            # Store in cache
            await cache.set(cache_key, result, ttl=ttl)

            return result

        return wrapper
    return decorator


# Predefined TTLs for different data types
class CacheTTL:
    """Standard TTL values for different cache types"""
    DASHBOARD = 300  # 5 minutes
    COMPLIANCE_ASSESSMENT = 3600  # 1 hour
    INVENTORY_SUMMARY = 300  # 5 minutes
    INVENTORY_RESOURCES = 180  # 3 minutes
    ACCOUNT_METRICS = 600  # 10 minutes
    LLM_RESPONSE = 1800  # 30 minutes (for compliance analysis)


# Example usage functions
async def clear_account_cache(account_id: str):
    """Clear all cache entries for an account"""
    cache = get_cache()
    patterns = [
        f"dashboard:*:{account_id}",
        f"inventory:*:{account_id}",
        f"compliance:*:{account_id}",
        f"metrics:*:{account_id}"
    ]

    total_cleared = 0
    for pattern in patterns:
        cleared = await cache.clear_pattern(pattern)
        total_cleared += cleared

    logger.info(f"Cleared {total_cleared} cache entries for account {account_id}")
    return total_cleared


async def warm_cache_for_account(account_id: str):
    """Pre-populate cache for an account (cache warming)"""
    # This would be implemented to pre-fetch common queries
    # Example: dashboard data, inventory summary, etc.
    pass
