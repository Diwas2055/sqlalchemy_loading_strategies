"""Enterprise caching layer with Redis."""

import json
import pickle
import hashlib
from typing import Any, Optional
from datetime import timedelta
import logging

import redis.asyncio as redis
from sqlalchemy import select
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class CacheManager:
    """Enterprise-grade caching with Redis."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis = redis.from_url(redis_url, decode_responses=True)
        self.default_ttl = timedelta(minutes=5)

    def _generate_key(self, prefix: str, identifier: Any) -> str:
        """Generate cache key from identifier."""
        if isinstance(identifier, dict):
            key_str = json.dumps(identifier, sort_keys=True)
        else:
            key_str = str(identifier)

        hash_val = hashlib.sha256(key_str.encode()).hexdigest()[:16]
        return f"{prefix}:{hash_val}"

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            data = await self.redis.get(key)
            if data:
                return pickle.loads(data.encode())
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[timedelta] = None,
    ) -> bool:
        """Set value in cache."""
        try:
            serialized = pickle.dumps(value)
            expiry = int((ttl or self.default_ttl).total_seconds())
            await self.redis.setex(key, expiry, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        try:
            await self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate all keys matching pattern."""
        try:
            keys = await self.redis.keys(pattern)
            if keys:
                return await self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Cache invalidate error: {e}")
            return 0

    async def get_or_set(
        self,
        key: str,
        getter_func,
        ttl: Optional[timedelta] = None,
    ) -> Any:
        """Get from cache or compute and store."""
        cached = await self.get(key)
        if cached is not None:
            logger.debug(f"Cache hit: {key}")
            return cached

        logger.debug(f"Cache miss: {key}")
        value = await getter_func()
        await self.set(key, value, ttl)
        return value


class QueryCache:
    """Cache for database queries."""

    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager

    def _query_key(self, query, params: dict = None) -> str:
        """Generate cache key from query."""
        query_str = str(query.compile(compile_kwargs={"literal_binds": True}))
        if params:
            query_str += json.dumps(params, sort_keys=True)
        return self.cache._generate_key("query", query_str)

    async def get_query_result(
        self,
        query,
        session: Session,
        ttl: Optional[timedelta] = None,
    ) -> Any:
        """Execute query with caching."""
        key = self._query_key(query)

        async def execute_query():
            result = await session.execute(query)
            return result.scalars().all()

        return await self.cache.get_or_set(key, execute_query, ttl)

    async def invalidate_model(self, model_name: str) -> int:
        """Invalidate all caches for a model."""
        return await self.cache.invalidate_pattern(f"query:*{model_name.lower()}*")


class CachedRepository:
    """Repository pattern with built-in caching."""

    def __init__(self, model_class, cache_manager: CacheManager):
        self.model = model_class
        self.cache = cache_manager
        self.cache_ttl = timedelta(minutes=10)

    async def get_by_id(self, session: Session, id: str, tenant_id: str):
        """Get by ID with caching."""
        cache_key = f"{self.model.__tablename__}:{tenant_id}:{id}"

        async def fetch():
            result = await session.execute(
                select(self.model).where(
                    self.model.id == id,
                    self.model.tenant_id == tenant_id,
                )
            )
            return result.scalar_one_or_none()

        return await self.cache.get_or_set(cache_key, fetch, self.cache_ttl)

    async def invalidate(self, id: str, tenant_id: str):
        """Invalidate cache for specific record."""
        cache_key = f"{self.model.__tablename__}:{tenant_id}:{id}"
        await self.cache.delete(cache_key)


async def warm_cache(cache_manager: CacheManager, session: Session):
    """Pre-populate cache with frequently accessed data."""
    from app.models.sql import Book, Author

    result = await session.execute(select(Book).limit(100))
    books = result.scalars().all()

    for book in books:
        key = f"books:{book.id}"
        await cache_manager.set(key, book, timedelta(hours=1))

    logger.info(f"Warmed cache with {len(books)} books")
