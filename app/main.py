from app.core.logging import setup_logging
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.database import engine, Base
from app.api.v1 import api_router
from app.api import health
from app import models  # loads models in memory
from app.core.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="knockknock",
        lifespan=lifespan,
    )
    app.include_router(health.router)
    app.include_router(api_router)
    register_exception_handlers(app)
    setup_logging()
    return app


app = create_app()
