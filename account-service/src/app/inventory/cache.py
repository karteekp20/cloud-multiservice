"""Caching Layer for Inventory

High-performance caching with TTL support for inventory data.
"""

from typing import Optional, Any, Dict
from datetime import datetime, timedelta, UTC
from functools import wraps
import asyncio
import hashlib
import json

from app.core.logging import get_logger

logger = get_logger(__name__)


class CacheEntry:
    """Single cache entry with TTL"""
    
    def __init__(self, data: Any, ttl_seconds: int):
        self.data = data
        self.created_at = datetime.now(UTC)
        self.ttl_seconds = ttl_seconds
    
    def is_expired(self) -> bool:
        """Check if entry has expired"""
        age = (datetime.now(UTC) - self.created_at).total_seconds()
        return age > self.ttl_seconds
    
    def get(self) -> Optional[Any]:
        """Get data if not expired"""
        if self.is_expired():
            return None
        return self.data


class InventoryCache:
    """Thread-safe inventory cache with TTL"""
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            value = entry.get()
            
            if value is None:
                # Remove expired entry
                del self._cache[key]
                return None
            
            return value
    
    async def set(self, key: str, value: Any) -> None:
        """Set value in cache"""
        async with self._lock:
            # Remove oldest entries if cache is full
            if len(self._cache) >= self.max_size:
                oldest_key = min(
                    self._cache.keys(),
                    key=lambda k: self._cache[k].created_at
                )
                del self._cache[oldest_key]
                logger.debug(f"Cache evicted oldest entry: {oldest_key}")
            
            self._cache[key] = CacheEntry(value, self.ttl_seconds)
    
    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
    
    async def clear(self) -> None:
        """Clear entire cache"""
        async with self._lock:
            self._cache.clear()
    
    async def cleanup_expired(self) -> int:
        """Remove expired entries, return count removed"""
        async with self._lock:
            expired_keys = [
                k for k, v in self._cache.items()
                if v.is_expired()
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            if expired_keys:
                logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
            
            return len(expired_keys)
    
    async def size(self) -> int:
        """Get current cache size"""
        async with self._lock:
            return len(self._cache)
    
    @staticmethod
    def _make_key(*args, **kwargs) -> str:
        """Generate cache key from arguments"""
        key_data = json.dumps({
            'args': args,
            'kwargs': kwargs
        }, default=str, sort_keys=True)
        return hashlib.md5(key_data.encode()).hexdigest()


# Global cache instance
_inventory_cache: Optional[InventoryCache] = None


async def get_inventory_cache(max_size: int = 1000, ttl_seconds: int = 300) -> InventoryCache:
    """Get or create global inventory cache"""
    global _inventory_cache
    
    if _inventory_cache is None:
        _inventory_cache = InventoryCache(max_size, ttl_seconds)
    
    return _inventory_cache


def cached_async(ttl_seconds: int = 300):
    """Decorator for caching async function results"""
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = await get_inventory_cache(ttl_seconds=ttl_seconds)
            
            # Generate cache key
            cache_key = InventoryCache._make_key(func.__name__, *args, **kwargs)
            
            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit for {func.__name__}")
                return cached_value
            
            # Call function and cache result
            logger.debug(f"Cache miss for {func.__name__}, calling function")
            result = await func(*args, **kwargs)
            
            await cache.set(cache_key, result)
            
            return result
        
        return wrapper
    
    return decorator
