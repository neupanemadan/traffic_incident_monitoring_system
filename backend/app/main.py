from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.session import create_tables
from app.api.incidents import router as incidents_router
from app.api.websocket import router as ws_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: create DB tables.
    Shutdown: nothing to tear down (SQLite / aiosqlite closes cleanly).
    """
    await create_tables()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allows the Vue dev server (and any configured origins) to reach the API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ------------------------------------------------------------------ routes
    @app.get("/health", tags=["System"])
    async def health_check():
        """Liveness check — confirms the server is up and the DB is reachable."""
        return {
            "status": "ok",
            "version": settings.app_version,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    app.include_router(incidents_router)
    app.include_router(ws_router)

    return app


app = create_app()
