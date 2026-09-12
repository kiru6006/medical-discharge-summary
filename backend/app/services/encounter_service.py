from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.repositories.encounter_repo import EncounterRepository
from app.repositories.patient_repo import PatientRepository
from app.models.schemas import EncounterCreate, EncounterUpdate, EncounterResponse, EncounterDetailResponse, PaginatedResponse
from app.services.audit_service import AuditService


class EncounterService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = EncounterRepository(db)
        self.patient_repo = PatientRepository(db)
        self.audit = AuditService(db)

    def get_by_id(self, encounter_id: int) -> EncounterDetailResponse:
        enc = self.repo.get_detail(encounter_id)
        if not enc:
            raise HTTPException(status_code=404, detail=f"Encounter ID {encounter_id} not found")
        return enc

    def get_patient_encounters(
        self,
        mrn: str,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> PaginatedResponse[EncounterResponse]:
        patient = self.patient_repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")
        return self.repo.get_patient_encounters(patient.id, status=status, page=page, page_size=page_size)

    def create_encounter(self, data: EncounterCreate, actor: str = "Dr. K. S. Sharma") -> EncounterResponse:
        patient = self.patient_repo.get_by_mrn(data.patient_mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{data.patient_mrn}' not found")

        enc_data = {
            "patient_id": patient.id,
            "admission_date": data.admission_date,
            "discharge_date": data.discharge_date,
            "status": "active",
            "primary_diagnosis": data.primary_diagnosis,
            "secondary_diagnoses": data.secondary_diagnoses,
            "admitting_doctor": data.admitting_doctor or actor,
            "department": data.department or "Cardiology",
            "notes": data.notes,
        }

        encounter = self.repo.create(enc_data)

        # Audit log
        self.audit.log(
            actor=actor,
            action="create",
            entity_type="encounter",
            entity_id=encounter.id,
            description=f"Created admission encounter for {patient.name} ({patient.mrn}) on {data.admission_date}",
            after_state=data,
        )

        return EncounterResponse.model_validate(encounter)

    def update_encounter(self, encounter_id: int, data: EncounterUpdate, actor: str = "Dr. K. S. Sharma") -> EncounterResponse:
        encounter = self.repo.get_by_id(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter ID {encounter_id} not found")

        before_state = EncounterResponse.model_validate(encounter)
        updated = self.repo.update(encounter, data)
        after_state = EncounterResponse.model_validate(updated)

        # Audit log
        self.audit.log(
            actor=actor,
            action="update",
            entity_type="encounter",
            entity_id=updated.id,
            description=f"Updated encounter {encounter_id} details",
            before_state=before_state,
            after_state=after_state,
        )

        return after_state
