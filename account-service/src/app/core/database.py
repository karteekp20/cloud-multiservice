"""Database Configuration and Session Management"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool, QueuePool

from app.core.config import settings

# Create async engine with connection pooling
if settings.ENVIRONMENT == "production":
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=10,
        poolclass=QueuePool,
        pool_pre_ping=True,  # Test connections before using
        connect_args={
            "timeout": 30,
            "command_timeout": 30,
            "server_settings": {
                "application_name": settings.SERVER_NAME,
                "jit": "off",
            },
        },
    )
else:
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        poolclass=NullPool,
        connect_args={
            "timeout": 30,
            "command_timeout": 30,
            "server_settings": {
                "application_name": settings.SERVER_NAME,
                "jit": "off",
            },
        },
    )

# Create async session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting database session.
    
    Usage in routes:
        async def some_route(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database - create all tables"""
    from sqlmodel import SQLModel
    # Import all models to register them with SQLModel.metadata
    import app.models  # noqa: F401
    from app.inventory import models, models_multicloud  # noqa: F401
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def close_db() -> None:
    """Close database connections"""
    await engine.dispose()
