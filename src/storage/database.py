"""
Database Connection and Initialization
"""
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from loguru import logger

from src.core.config import settings
from src.storage.models import Base

# Ensure SQLite directory exists before engine creation
if "sqlite" in settings.DATABASE_URL:
    # Extract path after last '///'
    try:
        db_path = settings.DATABASE_URL.split("///")[-1]
        parent = Path(db_path).parent
        parent.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.warning(f"Could not ensure DB directory exists: {e}")

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# Create session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def init_database():
    """Initialize database and create tables"""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def get_session() -> AsyncSession:
    """Get database session"""
    async with async_session_maker() as session:
        yield session


async def close_database():
    """Close database connections"""
    await engine.dispose()
    logger.info("Database connections closed")
