from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import __version__
from backend.api import health
from backend.config import get_settings
from backend.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(get_settings().db_path)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="TWCM API",
        description="The World of Curious Minds: local-first research reading companion.",
        version=__version__,
        lifespan=lifespan,
    )
    app.include_router(health.router)
    return app


app = create_app()
