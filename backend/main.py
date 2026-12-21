import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import __version__, auth, safety
from backend.api import auth as auth_api
from backend.api import data, health, notes, papers, structure, summary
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


log = logging.getLogger("twcm")

# Everything that returns your data. The home page files and /health stay open, so the sign-in
# screen can load and monitoring keeps working.
PROTECTED = (
    "/papers",
    "/notes",
    "/summary",
    "/backups",
    "/export",
    "/docs",
    "/redoc",
    "/openapi.json",
)
BACKUP_CHECK_SECONDS = 6 * 60 * 60


async def _backup_loop() -> None:
    """Make a daily backup of the database for as long as the app runs."""
    settings = get_settings()
    while True:
        try:
            made = await asyncio.to_thread(
                safety.maybe_daily_backup, settings.db_path, settings.backups_dir
            )
            if made:
                log.info("Database backup saved: %s", made.name)
        except Exception:  # a failed backup must never stop the app
            log.exception("Database backup failed")
        await asyncio.sleep(BACKUP_CHECK_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.papers_dir.mkdir(parents=True, exist_ok=True)
    init_db(settings.db_path)
    processing.recover_interrupted()
    task = asyncio.create_task(_backup_loop())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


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

    @app.middleware("http")
    async def require_sign_in(request: Request, call_next):
        path = request.url.path
        signed_in = auth.token_is_valid(request.cookies.get(auth.COOKIE))
        if path.startswith(PROTECTED) and not signed_in:
            return JSONResponse(
                status_code=401,
                content={"detail": {"code": "login_required", "message": "Please sign in."}},
            )
        return await call_next(request)

    app.include_router(auth_api.router)
    app.include_router(health.router)
    app.include_router(structure.router)  # first, so /papers/process-all is never read as an id
    app.include_router(papers.router)
    app.include_router(data.router)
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
