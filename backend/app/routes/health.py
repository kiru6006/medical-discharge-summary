from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.config import settings
from app.models.schemas import HealthResponse, SystemConfigResponse

router = APIRouter(tags=["System & Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint to verify database and service connectivity."""
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    llm_status = "available" if settings.ANTHROPIC_API_KEY or settings.LLM_PROVIDER == "ollama" else "mock_mode"

    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        db=db_status,
        llm=llm_status,
    )


@router.get("/system/config", response_model=SystemConfigResponse)
def get_system_config():
    """Retrieve operational system configuration."""
    return SystemConfigResponse(
        environment=settings.ENVIRONMENT,
        llm_provider=settings.LLM_PROVIDER,
        storage=settings.STORAGE_BACKEND,
        version=settings.APP_VERSION,
    )
