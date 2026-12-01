import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine, SessionLocal
from app.routes.health import router as health_router
from app.routes.patients import router as patients_router
from app.routes.encounters import router as encounters_router
from app.routes.documents import router as documents_router
from app.routes.medications import router as medications_router
from app.routes.timeline import router as timeline_router
from app.routes.audit import router as audit_router
from app.routes.summaries import router as summaries_router
from app.routes.system import router as system_router
from app.routes.clinical_intelligence import router as clinical_intelligence_router
from app.routes.verification import router as verification_router
from app.routes.workspace import router as workspace_router
from app.clinical_workspace.demo_seed import ensure_his_demo_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup & shutdown lifespan."""
    # Ensure database tables exist on startup
    Base.metadata.create_all(bind=engine)
    if settings.ENVIRONMENT.lower() != "production":
        with SessionLocal() as db:
            ensure_his_demo_seed(db)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="FastAPI Backend for Cardiology Discharge Summary Agent",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routers under /api/v1
app.include_router(health_router, prefix="/api/v1")
app.include_router(patients_router, prefix="/api/v1")
app.include_router(encounters_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(medications_router, prefix="/api/v1")
app.include_router(timeline_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(summaries_router, prefix="/api/v1")
app.include_router(system_router, prefix="/api/v1")
app.include_router(clinical_intelligence_router, prefix="/api/v1")
app.include_router(verification_router, prefix="/api/v1")
app.include_router(workspace_router, prefix="/api/v1")

# Production static file serving (FastAPI serves built React bundle)
if settings.SERVE_STATIC and os.path.exists(settings.STATIC_DIR):
    app.mount("/", StaticFiles(directory=settings.STATIC_DIR, html=True), name="static")
