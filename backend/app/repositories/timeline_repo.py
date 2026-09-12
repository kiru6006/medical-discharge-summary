from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.db import TimelineEvent, Encounter
from app.repositories.base import BaseRepository


class TimelineRepository(BaseRepository[TimelineEvent]):
    def __init__(self, db: Session):
        super().__init__(TimelineEvent, db)

    def get_by_encounter(
        self,
        encounter_id: int,
        event_type: Optional[str] = None
    ) -> list[TimelineEvent]:
        stmt = select(TimelineEvent).where(
            TimelineEvent.encounter_id == encounter_id,
            TimelineEvent.is_deleted == False
        )
        if event_type:
            stmt = stmt.where(TimelineEvent.event_type == event_type)
        stmt = stmt.order_by(TimelineEvent.event_datetime.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_by_patient(
        self,
        patient_id: int,
        event_type: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> list[TimelineEvent]:
        stmt = (
            select(TimelineEvent)
            .join(Encounter, TimelineEvent.encounter_id == Encounter.id)
            .where(
                Encounter.patient_id == patient_id,
                Encounter.is_deleted == False,
                TimelineEvent.is_deleted == False
            )
        )
        if event_type:
            stmt = stmt.where(TimelineEvent.event_type == event_type)
        if from_date:
            stmt = stmt.where(TimelineEvent.event_datetime >= from_date)
        if to_date:
            stmt = stmt.where(TimelineEvent.event_datetime <= to_date)

        stmt = stmt.order_by(TimelineEvent.event_datetime.asc())
        return list(self.db.execute(stmt).scalars().all())
