from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


async def create_app() -> FastAPI:
    app = FastAPI(
        title="knockknock",
        lifespan=lifespan,
    )
    return app


app = create_app()
