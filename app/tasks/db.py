from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import NullPool
from app.core.settings import settings

celery_engine = create_async_engine(
    settings.DATABASE_URL.get_secret_value(),
    poolclass=NullPool,
    echo=False,
)

CelerySessionLocal = async_sessionmaker(
    bind=celery_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
