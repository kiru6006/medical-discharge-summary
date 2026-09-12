from datetime import datetime, date
from typing import Optional, Any
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.db import Patient, Encounter, Document, Medication, ExtractedData
from app.repositories.patient_repo import PatientRepository
from app.models.schemas import (
    PatientCreate,
    PatientUpdate,
    PatientResponse,
    PatientRegisterRequest,
    PatientRegisterResponse,
    EncounterResponse,
    DocumentResponse,
    MedicationResponse,
    MedicalHistoryResponse,
    PatientHospitalItem,
    PaginatedResponse,
)
from app.services.audit_service import AuditService


class PatientService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = PatientRepository(db)
        self.audit = AuditService(db)

    def search_patients(
        self,
        query: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> PaginatedResponse[PatientResponse]:
        return self.repo.search_patients(query=query, page=page, page_size=page_size)

    def get_by_mrn(self, mrn: str) -> PatientResponse:
        patient = self.repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")

        enc_count = len(patient.encounters) if patient.encounters else 0
        last_visit = None
        if patient.encounters:
            sorted_encs = sorted(patient.encounters, key=lambda e: e.admission_date, reverse=True)
            last_visit = sorted_encs[0].admission_date

        return PatientResponse(
            id=patient.id,
            mrn=patient.mrn,
            name=patient.name,
            age=patient.age,
            gender=patient.gender,
            date_of_birth=patient.date_of_birth,
            blood_group=patient.blood_group,
            phone=patient.phone,
            email=patient.email,
            address=patient.address,
            emergency_contact_name=patient.emergency_contact_name,
            emergency_contact_phone=patient.emergency_contact_phone,
            referring_doctor=patient.referring_doctor,
            referring_hospital=patient.referring_hospital,
            insurance_provider=patient.insurance_provider,
            insurance_policy_number=patient.insurance_policy_number,
            created_at=patient.created_at,
            updated_at=patient.updated_at,
            encounter_count=enc_count,
            last_visit_date=last_visit,
        )

    def _generate_mrn(self) -> str:
        """Generate formatted MRN: MRN-YYYY-NNNN."""
        current_year = datetime.now().year
        prefix = f"MRN-{current_year}-"

        # Find highest sequence for current year
        stmt = (
            select(Patient.mrn)
            .where(Patient.mrn.like(f"{prefix}%"))
            .order_by(Patient.mrn.desc())
        )
        existing_mrns = self.db.execute(stmt).scalars().all()

        max_seq = 0
        for m in existing_mrns:
            try:
                seq_str = m.replace(prefix, "")
                seq_num = int(seq_str)
                if seq_num > max_seq:
                    max_seq = seq_num
            except (ValueError, TypeError):
                continue

        next_seq = max_seq + 1
        return f"{prefix}{next_seq:04d}"

    def register_patient(
        self,
        data: PatientRegisterRequest,
        actor: str = "Dr. K. S. Sharma"
    ) -> PatientRegisterResponse:
        """First-time patient walk-in registration + auto-created initial encounter (UC-10)."""
        mrn = self._generate_mrn()

        # Create Patient
        patient = Patient(
            mrn=mrn,
            name=data.name.strip(),
            age=data.age,
            gender=data.gender,
            date_of_birth=data.date_of_birth,
            blood_group=data.blood_group,
            phone=data.phone,
            email=data.email,
            address=data.address,
            emergency_contact_name=data.emergency_contact_name,
            emergency_contact_phone=data.emergency_contact_phone,
            referring_doctor=data.referring_doctor,
            referring_hospital=data.referring_hospital,
            insurance_provider=data.insurance_provider,
            insurance_policy_number=data.insurance_policy_number,
        )
        self.db.add(patient)
        self.db.flush()

        # Create Initial Encounter
        today = date.today()
        encounter = Encounter(
            patient_id=patient.id,
            admission_date=today,
            status="active",
            encounter_type=data.encounter_type or "outpatient_consultation",
            admitting_doctor=data.admitting_doctor or "Dr. K. S. Sharma",
            department="Cardiology",
            notes=data.chief_complaint,
            primary_diagnosis="Under Outpatient Evaluation",
        )
        self.db.add(encounter)
        self.db.commit()
        self.db.refresh(patient)
        self.db.refresh(encounter)

        # Audit log
        self.audit.log(
            actor=actor,
            action="register",
            entity_type="patient",
            entity_id=patient.id,
            description=f"Registered walk-in patient {patient.name} ({patient.mrn}) with initial {encounter.encounter_type} encounter #{encounter.id}",
            after_state={"mrn": mrn, "name": patient.name, "encounter_id": encounter.id},
        )

        return PatientRegisterResponse(
            patient=PatientResponse.model_validate(patient),
            encounter=EncounterResponse.model_validate(encounter),
        )

    def create_patient(self, data: PatientCreate, actor: str = "Dr. K. S. Sharma") -> PatientResponse:
        existing = self.repo.get_by_mrn(data.mrn)
        if existing:
            raise HTTPException(status_code=409, detail=f"Patient with MRN '{data.mrn}' already exists")

        patient = self.repo.create(data)

        # Audit log
        self.audit.log(
            actor=actor,
            action="create",
            entity_type="patient",
            entity_id=patient.id,
            description=f"Created patient {patient.name} ({patient.mrn})",
            after_state=data,
        )

        return PatientResponse.model_validate(patient)

    def update_patient(self, mrn: str, data: PatientUpdate, actor: str = "Dr. K. S. Sharma") -> PatientResponse:
        patient = self.repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")

        before_state = PatientResponse.model_validate(patient)
        updated = self.repo.update(patient, data)
        after_state = PatientResponse.model_validate(updated)

        # Audit log
        self.audit.log(
            actor=actor,
            action="update",
            entity_type="patient",
            entity_id=updated.id,
            description=f"Updated demographics for patient {updated.name} ({updated.mrn})",
            before_state=before_state,
            after_state=after_state,
        )

        return after_state

    def get_external_records(self, mrn: str) -> list[DocumentResponse]:
        """Retrieve all documents marked as external records across encounters (UC-11)."""
        patient = self.repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")

        enc_ids = [e.id for e in patient.encounters]
        if not enc_ids:
            return []

        stmt = (
            select(Document)
            .where(Document.encounter_id.in_(enc_ids), Document.is_external == True, Document.is_deleted == False)
            .order_by(Document.document_date.desc().nullslast(), Document.created_at.desc())
        )
        docs = self.db.execute(stmt).scalars().all()
        return [DocumentResponse.model_validate(d) for d in docs]

    def get_medical_history(self, mrn: str) -> MedicalHistoryResponse:
        """Aggregated medical history profile from external and past hospital records (UC-11)."""
        patient = self.repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")

        enc_ids = [e.id for e in patient.encounters]
        comorbidities_set = set()
        past_procedures = []
        baseline_meds = []
        ext_count = 0

        if enc_ids:
            # External documents count
            ext_doc_stmt = select(Document).where(
                Document.encounter_id.in_(enc_ids),
                Document.is_external == True,
                Document.is_deleted == False,
            )
            ext_docs = self.db.execute(ext_doc_stmt).scalars().all()
            ext_count = len(ext_docs)

            # Extracted data from external docs
            ext_doc_ids = [d.id for d in ext_docs]
            if ext_doc_ids:
                data_stmt = select(ExtractedData).where(
                    ExtractedData.document_id.in_(ext_doc_ids)
                )
                ext_data_records = self.db.execute(data_stmt).scalars().all()

                for record in ext_data_records:
                    if record.data_type == "diagnosis" and isinstance(record.data, dict):
                        diag_name = record.data.get("name")
                        if diag_name:
                            comorbidities_set.add(diag_name)
                    elif record.data_type == "procedure" and isinstance(record.data, dict):
                        past_procedures.append({
                            "name": record.data.get("name", "Cardiovascular Procedure"),
                            "date": record.data.get("date"),
                            "details": record.data.get("details"),
                        })

            # Existing medications
            meds_stmt = select(Medication).where(
                Medication.encounter_id.in_(enc_ids),
                Medication.is_deleted == False,
            )
            meds = self.db.execute(meds_stmt).scalars().all()
            baseline_meds = [MedicationResponse.model_validate(m) for m in meds]

        return MedicalHistoryResponse(
            patient_mrn=mrn,
            comorbidities=sorted(list(comorbidities_set)),
            past_procedures=past_procedures,
            baseline_medications=baseline_meds,
            external_documents_count=ext_count,
        )

    def get_patient_hospitals(self, mrn: str) -> list[PatientHospitalItem]:
        """Aggregate unique hospital sources and date ranges for a patient."""
        patient = self.repo.get_by_mrn(mrn)
        if not patient:
            raise HTTPException(status_code=404, detail=f"Patient with MRN '{mrn}' not found")

        stmt = (
            select(Document)
            .join(Encounter, Document.encounter_id == Encounter.id)
            .where(
                Encounter.patient_id == patient.id,
                Document.is_deleted == False
            )
        )
        docs = list(self.db.execute(stmt).scalars().all())

        hospitals_map: dict[str, dict[str, Any]] = {}
        for d in docs:
            h_name = d.source_hospital_name or d.source_hospital or "Home Hospital"
            if h_name not in hospitals_map:
                hospitals_map[h_name] = {
                    "hospital_name": h_name,
                    "hospital_city": d.source_hospital_city,
                    "hospital_type": d.source_hospital_type or "corporate_chain",
                    "is_external": d.is_external,
                    "document_count": 0,
                    "dates": []
                }
            hospitals_map[h_name]["document_count"] += 1
            if d.document_date:
                hospitals_map[h_name]["dates"].append(d.document_date.isoformat())

        result = []
        for h in hospitals_map.values():
            sorted_dates = sorted(h["dates"]) if h["dates"] else []
            earliest = sorted_dates[0] if sorted_dates else None
            latest = sorted_dates[-1] if sorted_dates else None
            result.append(PatientHospitalItem(
                hospital_name=h["hospital_name"],
                hospital_city=h["hospital_city"],
                hospital_type=h["hospital_type"],
                is_external=h["is_external"],
                document_count=h["document_count"],
                date_range={"earliest": earliest, "latest": latest}
            ))

        return result

