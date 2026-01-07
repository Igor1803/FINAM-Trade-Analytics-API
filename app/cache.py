import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
import json
import hashlib
from app.config import settings


class SimpleCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self):
        self._cache: Dict[str, Tuple[Any, datetime]] = {}
        self._lock = asyncio.Lock()
    
    def _generate_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments"""
        key_data = {
            "args": args,
            "kwargs": sorted(kwargs.items())
        }
        key_string = json.dumps(key_data, default=str, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired"""
        async with self._lock:
            if key in self._cache:
                value, expires_at = self._cache[key]
                if datetime.now() < expires_at:
                    return value
                else:
                    # Remove expired entry
                    del self._cache[key]
            return None
    
    async def set(self, key: str, value: Any, ttl_seconds: int = None) -> None:
        """Set value in cache with TTL"""
        if ttl_seconds is None:
            ttl_seconds = settings.cache_ttl_seconds
        
        expires_at = datetime.now() + timedelta(seconds=ttl_seconds)
        
        async with self._lock:
            self._cache[key] = (value, expires_at)
    
    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        async with self._lock:
            self._cache.pop(key, None)
    
    async def clear(self) -> None:
        """Clear all cache entries"""
        async with self._lock:
            self._cache.clear()
    
    async def cleanup_expired(self) -> None:
        """Remove expired entries from cache"""
        now = datetime.now()
        async with self._lock:
            expired_keys = [
                key for key, (_, expires_at) in self._cache.items()
                if now >= expires_at
            ]
            for key in expired_keys:
                del self._cache[key]


# Global cache instance
cache = SimpleCache()


def cache_key_for_request(method: str, endpoint: str, **params) -> str:
    """Generate cache key for API requests"""
    return cache._generate_key(method, endpoint, **params)


async def cached_api_call(cache_key: str, api_call_func, *args, **kwargs):
    """Execute API call with caching"""
    # Try to get from cache first
    cached_result = await cache.get(cache_key)
    if cached_result is not None:
        return cached_result
    
    # Execute API call
    result = await api_call_func(*args, **kwargs)
    
    # Cache the result
    await cache.set(cache_key, result)
    
    return result