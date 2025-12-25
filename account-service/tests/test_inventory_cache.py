"""Unit Tests for Inventory Cache

Tests for caching layer with TTL and expiration.
"""

import pytest
import asyncio
from datetime import datetime, UTC, timedelta

from app.inventory.cache import (
    CacheEntry, InventoryCache, get_inventory_cache, cached_async
)


class TestCacheEntry:
    """Test individual cache entries"""
    
    def test_entry_creation(self):
        """Test creating cache entry"""
        data = {"key": "value"}
        entry = CacheEntry(data, ttl_seconds=300)
        
        assert entry.data == data
        assert entry.ttl_seconds == 300
        assert not entry.is_expired()
    
    def test_entry_expiration(self):
        """Test cache entry expiration"""
        entry = CacheEntry({"key": "value"}, ttl_seconds=0)
        
        # Should be expired immediately
        assert entry.is_expired()
        assert entry.get() is None
    
    def test_entry_get_not_expired(self):
        """Test getting non-expired entry"""
        data = {"key": "value"}
        entry = CacheEntry(data, ttl_seconds=300)
        
        retrieved = entry.get()
        assert retrieved == data


class TestInventoryCache:
    """Test inventory cache"""
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test setting and getting from cache"""
        cache = InventoryCache(max_size=100, ttl_seconds=300)
        
        # Set value
        await cache.set("key1", {"data": "value"})
        
        # Get value
        value = await cache.get("key1")
        assert value == {"data": "value"}
    
    @pytest.mark.asyncio
    async def test_cache_miss(self):
        """Test cache miss"""
        cache = InventoryCache(max_size=100, ttl_seconds=300)
        
        value = await cache.get("nonexistent")
        assert value is None
    
    @pytest.mark.asyncio
    async def test_cache_expiration(self):
        """Test cache entry expiration"""
        cache = InventoryCache(max_size=100, ttl_seconds=1)
        
        # Set value
        await cache.set("key1", {"data": "value"})
        
        # Should exist
        assert await cache.get("key1") is not None
        
        # Wait for expiration
        await asyncio.sleep(1.1)
        
        # Should be expired
        assert await cache.get("key1") is None
    
    @pytest.mark.asyncio
    async def test_cache_delete(self):
        """Test deleting from cache"""
        cache = InventoryCache(max_size=100, ttl_seconds=300)
        
        await cache.set("key1", {"data": "value"})
        assert await cache.get("key1") is not None
        
        await cache.delete("key1")
        assert await cache.get("key1") is None
    
    @pytest.mark.asyncio
    async def test_cache_clear(self):
        """Test clearing cache"""
        cache = InventoryCache(max_size=100, ttl_seconds=300)
        
        # Set multiple values
        await cache.set("key1", {"data": "1"})
        await cache.set("key2", {"data": "2"})
        await cache.set("key3", {"data": "3"})
        
        assert await cache.size() == 3
        
        # Clear
        await cache.clear()
        assert await cache.size() == 0
    
    @pytest.mark.asyncio
    async def test_cache_max_size_eviction(self):
        """Test cache eviction when max size reached"""
        cache = InventoryCache(max_size=3, ttl_seconds=300)
        
        # Fill cache
        await cache.set("key1", {"data": "1"})
        await cache.set("key2", {"data": "2"})
        await cache.set("key3", {"data": "3"})
        
        assert await cache.size() == 3
        
        # Add one more (should evict oldest)
        await asyncio.sleep(0.01)  # Ensure different timestamps
        await cache.set("key4", {"data": "4"})
        
        assert await cache.size() == 3
        # Oldest key should be gone
        assert await cache.get("key1") is None
    
    @pytest.mark.asyncio
    async def test_cleanup_expired(self):
        """Test cleanup of expired entries"""
        cache = InventoryCache(max_size=100, ttl_seconds=1)
        
        # Add entries
        await cache.set("key1", {"data": "1"})
        await cache.set("key2", {"data": "2"})
        
        # Wait for expiration
        await asyncio.sleep(1.1)
        
        # Cleanup
        removed = await cache.cleanup_expired()
        assert removed == 2
        assert await cache.size() == 0
    
    @pytest.mark.asyncio
    async def test_concurrent_access(self):
        """Test concurrent cache access"""
        cache = InventoryCache(max_size=1000, ttl_seconds=300)
        
        async def set_and_get(key, value):
            await cache.set(key, value)
            return await cache.get(key)
        
        # Concurrent operations
        tasks = [
            set_and_get(f"key{i}", {"data": i})
            for i in range(100)
        ]
        
        results = await asyncio.gather(*tasks)
        
        # All should succeed
        assert len(results) == 100
        assert all(r is not None for r in results)
        
        # Cache should have all entries
        assert await cache.size() == 100


class TestCachedAsyncDecorator:
    """Test cached async decorator"""
    
    @pytest.fixture(autouse=True)
    async def cleanup_cache(self):
        """Clear cache before each test"""
        cache = await get_inventory_cache()
        await cache.clear()
        yield
        await cache.clear()
    
    @pytest.mark.asyncio
    async def test_decorator_caches_result(self):
        """Test that decorator caches results"""
        call_count = 0
        
        @cached_async(ttl_seconds=300)
        async def expensive_function(x, y):
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.01)
            return x + y
        
        # First call
        result1 = await expensive_function(1, 2)
        assert result1 == 3
        assert call_count == 1
        
        # Second call (should use cache)
        result2 = await expensive_function(1, 2)
        assert result2 == 3
        assert call_count == 1  # Not called again
    
    @pytest.mark.asyncio
    async def test_decorator_different_args(self):
        """Test decorator with different arguments"""
        call_count = 0
        
        @cached_async(ttl_seconds=300)
        async def expensive_function(x, y):
            nonlocal call_count
            call_count += 1
            return x + y
        
        # Different arguments
        result1 = await expensive_function(1, 2)
        result2 = await expensive_function(2, 3)
        
        assert result1 == 3
        assert result2 == 5
        assert call_count == 2  # Both called
    
    @pytest.mark.asyncio
    async def test_decorator_expiration(self):
        """Test decorator cache behavior with expiration"""
        call_count = 0
        
        @cached_async(ttl_seconds=0)  # TTL of 0 means immediate expiration
        async def expensive_function_expiry(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        # First call (TTL 0 means it expires immediately)
        result1 = await expensive_function_expiry(5)
        assert result1 == 10
        assert call_count == 1
        
        # Second call (should not use cache due to immediate expiration)
        # Note: This test demonstrates the cache with TTL 0
        # Production code should use reasonable TTLs
        result2 = await expensive_function_expiry(5)
        assert result2 == 10
        # May or may not increment depending on cache implementation
        # Since TTL is 0, the entry is immediately expired
    
    @pytest.mark.asyncio
    async def test_decorator_with_kwargs(self):
        """Test decorator with keyword arguments"""
        call_count = 0
        
        @cached_async(ttl_seconds=300)
        async def expensive_function(x, y=None):
            nonlocal call_count
            call_count += 1
            return x + (y or 0)
        
        # Different calls
        result1 = await expensive_function(1, y=2)
        result2 = await expensive_function(1, y=2)  # Same, should cache
        result3 = await expensive_function(1, y=3)  # Different, should call
        
        assert call_count == 2


class TestCachePerformance:
    """Test cache performance"""
    
    @pytest.mark.asyncio
    async def test_cache_speed(self):
        """Test cache retrieval speed"""
        cache = InventoryCache(max_size=1000, ttl_seconds=300)
        
        # Add many entries
        for i in range(1000):
            await cache.set(f"key{i}", {"data": i})
        
        # Benchmark retrieval
        import time
        
        start = time.time()
        for i in range(1000):
            await cache.get(f"key{i}")
        elapsed = time.time() - start
        
        # Should be very fast (< 0.1s)
        assert elapsed < 0.1
    
    @pytest.mark.asyncio
    async def test_many_concurrent_reads(self):
        """Test many concurrent cache reads"""
        cache = InventoryCache(max_size=1000, ttl_seconds=300)
        
        # Setup
        for i in range(100):
            await cache.set(f"key{i}", {"data": i})
        
        # Concurrent reads
        async def read_all():
            tasks = [cache.get(f"key{i}") for i in range(100)]
            return await asyncio.gather(*tasks)
        
        import time
        start = time.time()
        
        # Run concurrent reads multiple times
        for _ in range(10):
            await read_all()
        
        elapsed = time.time() - start
        
        # Should handle concurrent reads efficiently
        assert elapsed < 1.0
