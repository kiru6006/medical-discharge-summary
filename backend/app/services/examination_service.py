from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.db import ExaminationFindings, Encounter
from app.models.schemas import ExaminationFindingsCreate, ExaminationFindingsResponse
from app.services.audit_service import AuditService


class ExaminationService:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)

    def get_examination_findings(self, encounter_id: int) -> Optional[ExaminationFindingsResponse]:
        stmt = select(ExaminationFindings).where(
            ExaminationFindings.encounter_id == encounter_id,
            ExaminationFindings.is_deleted == False
        )
        exam = self.db.execute(stmt).scalars().first()
        if not exam:
            return None
        return ExaminationFindingsResponse.model_validate(exam)

    def save_examination_findings(
        self,
        encounter_id: int,
        data: ExaminationFindingsCreate,
        actor: str = "Dr. K. S. Sharma"
    ) -> ExaminationFindingsResponse:
        encounter = self.db.query(Encounter).filter(Encounter.id == encounter_id).first()
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")

        # Auto-calculate BMI if weight (kg) and height (cm) are provided
        calculated_bmi = None
        if data.weight_kg and data.height_cm and data.height_cm > 0:
            height_m = data.height_cm / 100.0
            calculated_bmi = round(data.weight_kg / (height_m * height_m), 1)

        stmt = select(ExaminationFindings).where(
            ExaminationFindings.encounter_id == encounter_id,
            ExaminationFindings.is_deleted == False
        )
        existing = self.db.execute(stmt).scalars().first()

        before_state = None
        if existing:
            before_state = ExaminationFindingsResponse.model_validate(existing)
            # Update fields
            for key, val in data.model_dump().items():
                setattr(existing, key, val)
            existing.bmi = calculated_bmi
            self.db.commit()
            self.db.refresh(existing)
            exam = existing
        else:
            exam_data = data.model_dump()
            exam_data["bmi"] = calculated_bmi
            exam_data["encounter_id"] = encounter_id
            exam = ExaminationFindings(**exam_data)
            self.db.add(exam)
            self.db.commit()
            self.db.refresh(exam)

        after_state = ExaminationFindingsResponse.model_validate(exam)

        # Audit log
        self.audit.log(
            actor=actor,
            action="update" if existing else "create",
            entity_type="examination_findings",
            entity_id=exam.id,
            description=f"Saved physical examination findings for encounter #{encounter_id} (BMI: {calculated_bmi or 'N/A'})",
            before_state=before_state,
            after_state=after_state,
        )

        return after_state
