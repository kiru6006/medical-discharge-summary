from app.routes.health import router as health_router
from app.routes.patients import router as patients_router
from app.routes.encounters import router as encounters_router
from app.routes.documents import router as documents_router
from app.routes.medications import router as medications_router
from app.routes.timeline import router as timeline_router
from app.routes.audit import router as audit_router
from app.routes.summaries import router as summaries_router

__all__ = [
    "health_router",
    "patients_router",
    "encounters_router",
    "documents_router",
    "medications_router",
    "timeline_router",
    "audit_router",
    "summaries_router",
]
