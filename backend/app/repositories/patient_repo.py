from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, or_, func
from app.models.db import Patient, Encounter
from app.repositories.base import BaseRepository
from app.models.schemas import PaginatedResponse, PatientResponse


class PatientRepository(BaseRepository[Patient]):
    def __init__(self, db: Session):
        super().__init__(Patient, db)

    def get_by_mrn(self, mrn: str, include_deleted: bool = False) -> Optional[Patient]:
        stmt = select(Patient).where(Patient.mrn == mrn)
        if not include_deleted:
            stmt = stmt.where(Patient.is_deleted == False)
        return self.db.execute(stmt).scalar_one_or_none()

    def search_patients(
        self,
        query: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> PaginatedResponse[PatientResponse]:
        stmt = select(Patient).where(Patient.is_deleted == False)

        if query and query.strip():
            clean_q = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Patient.mrn.ilike(clean_q),
                    Patient.name.ilike(clean_q),
                    Patient.phone.ilike(clean_q),
                )
            )

        stmt = stmt.order_by(Patient.updated_at.desc())

        def map_patient(p: Patient) -> PatientResponse:
            enc_count = len(p.encounters) if p.encounters else 0
            last_visit = None
            if p.encounters:
                sorted_encs = sorted(p.encounters, key=lambda e: e.admission_date, reverse=True)
                last_visit = sorted_encs[0].admission_date

            return PatientResponse(
                id=p.id,
                mrn=p.mrn,
                name=p.name,
                age=p.age,
                gender=p.gender,
                date_of_birth=p.date_of_birth,
                blood_group=p.blood_group,
                phone=p.phone,
                email=p.email,
                address=p.address,
                emergency_contact_name=p.emergency_contact_name,
                emergency_contact_phone=p.emergency_contact_phone,
                created_at=p.created_at,
                updated_at=p.updated_at,
                encounter_count=enc_count,
                last_visit_date=last_visit,
            )

        return self.paginate(stmt, page=page, page_size=page_size, item_mapper=map_patient)
