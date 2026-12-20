from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import __version__
from backend.api import health, notes, papers, structure, summary
from backend.config import FRONTEND_DIR, get_settings
from backend.db import init_db
from backend.documents import processing
from backend.documents.errors import PaperError

NOT_BUILT = (
    "<!doctype html><meta charset=utf-8><title>TWCM</title>"
    "<body style='font:16px system-ui;max-width:34rem;margin:15vh auto;padding:0 1rem'>"
    "<h1>TWCM is running</h1><p>The home page has not been built yet. Run "
    "<code>make web</code>, then reload this page. The API is available at "
    "<a href='/docs'>/docs</a>.</p></body>"
)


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
    app.include_router(notes.router)
    app.include_router(summary.router)
    if (FRONTEND_DIR / "index.html").is_file():
        # Last, so every API route above wins. Serves the home page and its files.
        app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    else:

        @app.get("/", response_class=HTMLResponse, include_in_schema=False)
        def home_not_built():
            return HTMLResponse(NOT_BUILT, status_code=200)

    return app


app = create_app()
