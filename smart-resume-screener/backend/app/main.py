import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse

from backend.app.config import settings, BASE_DIR
from backend.app.db.database import init_db
from backend.app.api.routes import router as api_router

STATIC_DIR = BASE_DIR / "backend" / "app" / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    print(f"[{settings.APP_NAME}] Initializing database schema...")
    init_db()
    print(f"[{settings.APP_NAME}] Database ready. Starting server on http://localhost:8000")
    yield
    print(f"[{settings.APP_NAME}] Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Intelligent resume screening & candidate matching engine powered by Google Gemini LLM.",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(api_router, prefix="/api")

# Mount Static Files
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    """Serves the main recruiter frontend dashboard."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return HTMLResponse("<h1>Smart Resume Screener API is Running.</h1><p>Visit <a href='/docs'>/docs</a> for API documentation.</p>")
