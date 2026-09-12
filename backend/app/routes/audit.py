from typing import Optional, Any
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.audit_repo import AuditRepository
from app.models.schemas import AuditLogResponse, PaginatedResponse

router = APIRouter(prefix="/audit-logs", tags=["Audit & Compliance"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
def list_audit_logs(
    actor: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[int] = Query(None),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Retrieve filtered, paginated audit logs."""
    repo = AuditRepository(db)
    return repo.list_logs(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        from_date=from_date,
        to_date=to_date,
        page=page,
        page_size=page_size
    )


@router.get("/summary")
def get_audit_summary(
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    """Get aggregated action and AI summary metrics."""
    repo = AuditRepository(db)
    return repo.get_summary(from_date=from_date, to_date=to_date)


@router.get("/entity/{entity_type}/{entity_id}", response_model=list[AuditLogResponse])
def get_entity_history(
    entity_type: str,
    entity_id: int,
    db: Session = Depends(get_db)
):
    """Get complete audit history for a specific entity."""
    repo = AuditRepository(db)
    return repo.get_by_entity(entity_type=entity_type, entity_id=entity_id)
