import os
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()


def _build_engine():
    """
    Build the async engine. For SQLite we also ensure the data directory exists
    so the file can be created on first run (important inside Docker volumes).
    """
    url = settings.database_url
    if url.startswith("sqlite"):
        # Extract the file path from the URL and create parent dirs if needed
        db_path = url.split("///")[-1]
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    return create_async_engine(
        url,
        echo=settings.debug,      # Logs SQL when debug=True
        future=True,
    )


engine = _build_engine()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,    # Keep objects usable after commit without re-query
)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


async def create_tables() -> None:
    """Create all tables on startup. Safe to call repeatedly (IF NOT EXISTS)."""
    # Import all models here so Base.metadata knows about them before create_all
    import app.models.incident  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncSession:
    """
    FastAPI dependency — yields an async DB session and guarantees cleanup.

    Usage:
        async def my_route(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
