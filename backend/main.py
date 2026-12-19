from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend import __version__
from backend.api import health, papers, structure
from backend.config import get_settings
from backend.db import init_db
from backend.documents import processing
from backend.documents.errors import PaperError


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.papers_dir.mkdir(parents=True, exist_ok=True)
    init_db(settings.db_path)
    processing.recover_interrupted()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="TWCM API",
        description="The World of Curious Minds: local-first research reading companion.",
        version=__version__,
        lifespan=lifespan,
    )

    @app.exception_handler(PaperError)
    async def paper_error_handler(request: Request, exc: PaperError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.to_detail()})

    app.include_router(health.router)
    app.include_router(structure.router)  # first, so /papers/process-all is never read as an id
    app.include_router(papers.router)
    return app


app = create_app()
