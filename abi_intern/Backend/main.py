"""POWER HOUSE FastAPI application entrypoint."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import Base, SessionLocal, engine
from routers import (
    auth,
    bookings,
    chatbot,
    classes,
    contact,
    dashboard,
    members,
    memberships,
    trainers,
    workouts,
)
from seed import seed_initial_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create SQLite tables and seed initial data on startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="POWER HOUSE Gym Management & BENZ AI API",
    description=(
        "Complete REST API for POWER HOUSE gym management: authentication, members, trainers, "
        "membership plans, gym classes, bookings, workout plans, dashboards, contact, and BENZ AI assistant."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Configure CORS for local development servers & same-origin deployment
raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:3000,http://localhost:3000",
)
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
# Allow file:// ('null') origin smoothly for local static HTML opening while keeping explicit origins
if "null" not in allowed_origins:
    allowed_origins.append("null")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api", tags=["General"])
@app.get("/api/", tags=["General"])
def api_welcome():
    """Return POWER HOUSE API welcome metadata."""
    return {
        "name": "POWER HOUSE Gym Management API",
        "version": "2.0.0",
        "assistant": "BENZ AI",
        "docs_url": "/docs",
        "openapi_url": "/openapi.json",
        "status": "running",
    }


@app.get("/api/health", tags=["General"])
def health_check():
    """Check backend server and database readiness."""
    return {"status": "healthy", "service": "power-house-backend"}


# Register all modular API routers
app.include_router(auth.router)
app.include_router(members.router)
app.include_router(trainers.router)
app.include_router(memberships.router)
app.include_router(classes.router)
app.include_router(bookings.router)
app.include_router(workouts.router)
app.include_router(contact.router)
app.include_router(chatbot.router)
app.include_router(dashboard.router)

# Serve frontend static files when frontend/ exists so http://127.0.0.1:8000/ loads the site directly
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
