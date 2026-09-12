from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.timeline_service import TimelineService
from app.models.schemas import TimelineEventResponse

router = APIRouter(tags=["Timeline"])


@router.get("/timeline/encounter/{id}", response_model=list[TimelineEventResponse])
def get_encounter_timeline(
    id: int,
    event_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get encounter timeline events."""
    service = TimelineService(db)
    return service.get_by_encounter(id, event_type=event_type)


@router.get("/timeline/patient/{mrn}", response_model=list[TimelineEventResponse])
def get_patient_timeline(
    mrn: str,
    event_type: Optional[str] = Query(None),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    """Get longitudinal patient timeline events."""
    service = TimelineService(db)
    return service.get_by_patient(mrn, event_type=event_type, from_date=from_date, to_date=to_date)
