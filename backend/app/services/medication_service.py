from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.repositories.medication_repo import MedicationRepository
from app.repositories.patient_repo import PatientRepository
from app.repositories.encounter_repo import EncounterRepository
from app.models.schemas import (
    MedicationCreate, MedicationUpdate, MedicationResponse,
    MedicationDiff, MedicationChangeDetail, FieldChange
)
from app.services.audit_service import AuditService


class MedicationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = MedicationRepository(db)
        self.patient_repo = PatientRepository(db)
        self.encounter_repo = EncounterRepository(db)
        self.audit = AuditService(db)

    def get_by_encounter(self, encounter_id: int, status: Optional[str] = None) -> list[MedicationResponse]:
        meds = self.repo.get_by_encounter(encounter_id, status=status)
        return [MedicationResponse.model_validate(m) for m in meds]

    def get_current_for_patient(self, mrn: str) -> list[MedicationResponse]:
        patient = self.patient_repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient {mrn} not found")
        meds = self.repo.get_current_patient_medications(patient.id)
        return [MedicationResponse.model_validate(m) for m in meds]

    def update_medication(
        self,
        medication_id: int,
        data: MedicationUpdate,
        actor: str = "Dr. K. S. Sharma"
    ) -> MedicationResponse:
        med = self.repo.get_by_id(medication_id)
        if not med:
            raise HTTPException(status_code=404, detail=f"Medication {medication_id} not found")

        before_state = MedicationResponse.model_validate(med)
        updated = self.repo.update(med, data)
        after_state = MedicationResponse.model_validate(updated)

        self.audit.log(
            actor=actor,
            action="update",
            entity_type="medication",
            entity_id=medication_id,
            description=f"Updated medication {updated.drug_name} for encounter {updated.encounter_id}",
            before_state=before_state,
            after_state=after_state,
        )

        return after_state

    def compare_encounters(
        self,
        mrn: str,
        encounter_current_id: int,
        encounter_previous_id: int
    ) -> MedicationDiff:
        """Compute deterministic medication differences between two encounters."""
        curr_meds = self.repo.get_by_encounter(encounter_current_id)
        prev_meds = self.repo.get_by_encounter(encounter_previous_id)

        curr_map = {m.drug_name.lower().strip(): m for m in curr_meds}
        prev_map = {m.drug_name.lower().strip(): m for m in prev_meds}

        added: list[MedicationResponse] = []
        removed: list[MedicationResponse] = []
        modified: list[MedicationChangeDetail] = []
        unchanged: list[MedicationResponse] = []

        for name, c_med in curr_map.items():
            if name not in prev_map:
                added.append(MedicationResponse.model_validate(c_med))
            else:
                p_med = prev_map[name]
                changes: list[FieldChange] = []
                if c_med.dose != p_med.dose:
                    changes.append(FieldChange(field="dose", from_value=p_med.dose, to_value=c_med.dose))
                if c_med.frequency != p_med.frequency:
                    changes.append(FieldChange(field="frequency", from_value=p_med.frequency, to_value=c_med.frequency))
                if c_med.route != p_med.route:
                    changes.append(FieldChange(field="route", from_value=p_med.route, to_value=c_med.route))

                if changes:
                    modified.append(MedicationChangeDetail(
                        medication_id=c_med.id,
                        drug_name=c_med.drug_name,
                        changes=changes
                    ))
                else:
                    unchanged.append(MedicationResponse.model_validate(c_med))

        for name, p_med in prev_map.items():
            if name not in curr_map:
                removed.append(MedicationResponse.model_validate(p_med))

        return MedicationDiff(
            added=added,
            removed=removed,
            modified=modified,
            unchanged=unchanged,
        )
