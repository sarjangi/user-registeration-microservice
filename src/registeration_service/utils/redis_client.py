import redis.asyncio as redis
import json
from ..core.setting import settings
import logging
from typing import Optional, AsyncGenerator
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

class RedisClient:
    _pool = None

    @classmethod
    async def create(cls) -> 'RedisClient':
        """Factory method for creating a RedisClient instance"""
        self = cls()
        await self._initialize_pool()
        return self

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _initialize_pool(self):
        """Initialize Redis connection pool"""
        if self._pool is None:
            connection_params = {
                'host': settings.REDIS_HOST,
                'port': settings.REDIS_PORT,
                'db': settings.REDIS_DB,
                'decode_responses': True,
                'socket_timeout': 5,
                'socket_connect_timeout': 5
            }
            if settings.REDIS_PASSWORD:
                connection_params['password'] = settings.REDIS_PASSWORD

            self._pool = redis.ConnectionPool(**connection_params)
            conn = redis.Redis(connection_pool=self._pool)
            try:
                if not await conn.ping():
                    raise ConnectionError("Redis connection failed")
                logger.info("Redis connection established")
            except Exception as e:
                logger.error(f"Redis connection error: {str(e)}")
                self._pool = None
                raise

    async def get_client(self) -> redis.Redis:
        """Get a Redis client from the pool"""
        if not self._pool:
            await self._initialize_pool()
        return redis.Redis(connection_pool=self._pool)

    async def close(self):
        """Close the connection pool"""
        if self._pool:
            await self._pool.disconnect()
            self._pool = None

# Factory function for dependency injection
async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    """FastAPI dependency for Redis"""
    client = await RedisClient.create()
    try:
        yield await client.get_client()
    finally:
        await client.close()