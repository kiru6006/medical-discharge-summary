from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.db import Medication, Encounter
from app.repositories.base import BaseRepository


class MedicationRepository(BaseRepository[Medication]):
    def __init__(self, db: Session):
        super().__init__(Medication, db)

    def get_by_encounter(
        self,
        encounter_id: int,
        status: Optional[str] = None
    ) -> list[Medication]:
        stmt = select(Medication).where(
            Medication.encounter_id == encounter_id,
            Medication.is_deleted == False
        )
        if status:
            stmt = stmt.where(Medication.status == status)
        stmt = stmt.order_by(Medication.drug_name.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_current_patient_medications(self, patient_id: int) -> list[Medication]:
        # Get latest encounter
        stmt = (
            select(Encounter)
            .where(Encounter.patient_id == patient_id, Encounter.is_deleted == False)
            .order_by(Encounter.admission_date.desc())
            .limit(1)
        )
        latest_enc = self.db.execute(stmt).scalar_one_or_none()
        if not latest_enc:
            return []
        return self.get_by_encounter(latest_enc.id)
