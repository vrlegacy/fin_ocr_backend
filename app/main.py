import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import engine, get_db
from app import models
from app.routers import auth, expenses, ocr
from app.config import settings

logger = logging.getLogger("uvicorn.error")

# Create tables in Database (Supabase PostgreSQL / Local SQLite).
# Don't let a database outage stop the server from booting: the API still
# binds its port, and /health reports the database error instead.
try:
    models.Base.metadata.create_all(bind=engine)
except Exception as exc:
    logger.error("Database unavailable at startup, tables not created: %s", exc)

app = FastAPI(
    title="Finch Finance Backend API",
    description="Python FastAPI backend for Finch finance application",
    version="1.0.0"
)

# Configure CORS for frontend compatibility
origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:3000",
]

if settings.ALLOWED_ORIGINS:
    extra_origins = [o.strip().rstrip("/") for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
    origins.extend(extra_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(auth.router)
app.include_router(expenses.router)
app.include_router(ocr.router)

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "service": "Finch Finance Backend API"
    }

@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Liveness + database check. Used by uptime monitoring; the query also
    counts as database activity, which keeps a free-tier Supabase project
    from being paused."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Health check database query failed: %s", exc)
        return JSONResponse(status_code=503, content={"status": "error", "db": "unreachable"})
    return {"status": "ok", "db": "ok"}
