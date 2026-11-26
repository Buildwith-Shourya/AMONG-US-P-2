"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.database import close_db, connect_db, get_db_status
from app.routes import ai, ats, auth, dashboard, resumes


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Hackathon-ready Resume Builder & ATS Checker Backend API (FastAPI + MongoDB + Hybrid AI).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.cors_origins_list != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(resumes.router)
app.include_router(resumes.public_router)
app.include_router(ats.router)
app.include_router(ai.router)
app.include_router(dashboard.router)


@app.get("/", tags=["System"])
async def root() -> dict:
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


@app.get("/health", tags=["System"])
async def health_check() -> dict:
    return {
        "status": "ok",
        "database": get_db_status(),
        "ai_provider": settings.active_ai_provider,
    }
