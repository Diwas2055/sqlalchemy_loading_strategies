import random
from typing import AsyncGenerator, List
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
    AsyncEngine,
)
from sqlalchemy.orm import DeclarativeBase
from pydantic_settings import BaseSettings
import redis.asyncio as redis


class DatabaseSettings(BaseSettings):
    # Default to a local postgres for demo purposes, would be env vars in prod
    PRIMARY_DB_URL: str = "postgresql+asyncpg://user:password@localhost:5432/dbname"
    REPLICA_DB_URLS: List[str] = [
        "postgresql+asyncpg://user:password@localhost:5433/dbname",
        "postgresql+asyncpg://user:password@localhost:5434/dbname",
    ]
    REDIS_URL: str = "redis://localhost:6379/0"

    # Connection Pool Settings
    POOL_SIZE: int = 20
    MAX_OVERFLOW: int = 10
    POOL_TIMEOUT: int = 30
    POOL_RECYCLE: int = 1800

    class Config:
        env_file = ".env"


settings = DatabaseSettings()

# Redis Client
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


class DatabaseManager:
    def __init__(self):
        self.primary_engine: AsyncEngine = self._create_engine(settings.PRIMARY_DB_URL)
        self.replica_engines: List[AsyncEngine] = [
            self._create_engine(url) for url in settings.REPLICA_DB_URLS
        ]

        self.primary_session_factory = self._create_session_factory(self.primary_engine)
        self.replica_session_factories = [
            self._create_session_factory(engine) for engine in self.replica_engines
        ]

    def _create_engine(self, url: str) -> AsyncEngine:
        return create_async_engine(
            url,
            echo=False,
            pool_size=settings.POOL_SIZE,
            max_overflow=settings.MAX_OVERFLOW,
            pool_timeout=settings.POOL_TIMEOUT,
            pool_recycle=settings.POOL_RECYCLE,
        )

    def _create_session_factory(self, engine: AsyncEngine) -> async_sessionmaker:
        return async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    def get_read_factory(self) -> async_sessionmaker:
        """Round-robin selection of replica factory."""
        if not self.replica_session_factories:
            return self.primary_session_factory
        return random.choice(self.replica_session_factories)


db_manager = DatabaseManager()


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""

    pass


async def init_db() -> None:
    """Initialize database tables (Primary only)."""
    async with db_manager.primary_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_write_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting async DB session (Primary/Write)."""
    async with db_manager.primary_session_factory() as session:
        yield session


async def get_read_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting async DB session (Replica/Read)."""
    factory = db_manager.get_read_factory()
    async with factory() as session:
        yield session


# Helper for generic use where split isn't strictly enforced yet
get_db = get_write_db
