"""HireSphere FastAPI application entry point and static frontend mount."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import BACKEND_DIR, PROJECT_ROOT, get_settings
from app.database import init_db
from app.routes import analytics, auth, jobs, matching, reports, resumes


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title="HireSphere API",
        description="Smart Candidate Matching & Explainable AI Resume Analytics",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API routers
    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(jobs.router)
    app.include_router(matching.router)
    app.include_router(analytics.router)
    app.include_router(reports.router)

    @app.get("/api/health", tags=["Health"])
    def health_check():
        return {"status": "ok", "app": settings.APP_NAME}

    # Serve frontend static files seamlessly from the same origin when running uvicorn or Vercel
    frontend_dir = BACKEND_DIR / "frontend"
    if not frontend_dir.is_dir():
        frontend_dir = PROJECT_ROOT / "frontend"
    if frontend_dir.is_dir():
        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(str(frontend_dir / "index.html"))

        app.mount("/pages", StaticFiles(directory=str(frontend_dir / "pages")), name="pages")
        app.mount("/css", StaticFiles(directory=str(frontend_dir / "css")), name="css")
        app.mount("/js", StaticFiles(directory=str(frontend_dir / "js")), name="js")

    return app


app = create_app()
