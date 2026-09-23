from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.db import Encounter
from app.repositories.base import BaseRepository
from app.models.schemas import PaginatedResponse, EncounterResponse, EncounterDetailResponse, PatientResponse


class EncounterRepository(BaseRepository[Encounter]):
    def __init__(self, db: Session):
        super().__init__(Encounter, db)

    def get_patient_encounters(
        self,
        patient_id: int,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> PaginatedResponse[EncounterResponse]:
        stmt = select(Encounter).where(
            Encounter.patient_id == patient_id,
            Encounter.is_deleted == False
        )
        if status:
            stmt = stmt.where(Encounter.status == status)

        stmt = stmt.order_by(Encounter.admission_date.desc())
        return self.paginate(stmt, page=page, page_size=page_size)

    def get_detail(self, encounter_id: int) -> Optional[EncounterDetailResponse]:
        enc = self.get_by_id(encounter_id)
        if not enc:
            return None

        summary_status = None
        summary_id = None
        if enc.discharge_summaries:
            latest_summary = sorted(enc.discharge_summaries, key=lambda s: s.version, reverse=True)[0]
            summary_status = latest_summary.status
            summary_id = latest_summary.id

        patient_dto = None
        if enc.patient:
            patient_dto = PatientResponse(
                id=enc.patient.id,
                mrn=enc.patient.mrn,
                name=enc.patient.name,
                age=enc.patient.age,
                gender=enc.patient.gender,
                date_of_birth=enc.patient.date_of_birth,
                blood_group=enc.patient.blood_group,
                phone=enc.patient.phone,
                email=enc.patient.email,
                address=enc.patient.address,
                emergency_contact_name=enc.patient.emergency_contact_name,
                emergency_contact_phone=enc.patient.emergency_contact_phone,
                created_at=enc.patient.created_at,
                updated_at=enc.patient.updated_at,
            )

        return EncounterDetailResponse(
            id=enc.id,
            patient_id=enc.patient_id,
            admission_date=enc.admission_date,
            discharge_date=enc.discharge_date,
            status=enc.status,
            primary_diagnosis=enc.primary_diagnosis,
            secondary_diagnoses=enc.secondary_diagnoses,
            admitting_doctor=enc.admitting_doctor,
            department=enc.department,
            notes=enc.notes,
            created_at=enc.created_at,
            updated_at=enc.updated_at,
            patient=patient_dto,
            document_count=len([d for d in enc.documents if not d.is_deleted]) if enc.documents else 0,
            medication_count=len([m for m in enc.medications if not m.is_deleted]) if enc.medications else 0,
            summary_status=summary_status,
            discharge_summary_id=summary_id,
        )
