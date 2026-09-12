from typing import Optional
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.repositories.timeline_repo import TimelineRepository
from app.repositories.patient_repo import PatientRepository
from app.models.schemas import TimelineEventResponse


class TimelineService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TimelineRepository(db)
        self.patient_repo = PatientRepository(db)

    def get_by_encounter(
        self,
        encounter_id: int,
        event_type: Optional[str] = None
    ) -> list[TimelineEventResponse]:
        events = self.repo.get_by_encounter(encounter_id, event_type=event_type)
        return [TimelineEventResponse.model_validate(e) for e in events]

    def get_by_patient(
        self,
        mrn: str,
        event_type: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> list[TimelineEventResponse]:
        patient = self.patient_repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient {mrn} not found")
        events = self.repo.get_by_patient(
            patient_id=patient.id,
            event_type=event_type,
            from_date=from_date,
            to_date=to_date
        )
        return [TimelineEventResponse.model_validate(e) for e in events]
