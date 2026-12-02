"""Duplicate-guarded patient registration & atomic initial encounter creation."""

import hashlib
import re
import uuid
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models.db import (
    Patient,
    Encounter,
    Document,
    Medication,
    TimelineEvent,
    DischargeSummary,
    AuditLog,
)
from app.clinical_intelligence.models import ClinicalFact, ClinicalReportSummary
from app.clinical_workspace.constants import (
    OPD_TRANSITIONS,
    IPD_TRANSITIONS,
    CLINICAL_NOTE_TEMPLATES,
    PATIENT_360_CATEGORIES,
)
from app.clinical_workspace.models import (
    Organization,
    Department,
    HealthcareProfessional,
    CareTeamAssignment,
    InpatientAdmission,
    OutpatientConsultation,
    ClinicalNoteEntry,
)
from app.clinical_workspace.auth import (
    create_physician_session,
    get_authorized_patient_ids,
    assert_patient_access,
    assert_encounter_access,
)
from app.clinical_workspace.schemas import (
    ClinicianProfileResponse,
    PhysicianDashboardResponse,
    DirectoryPatientItem,
    DirectoryPatientsResponse,
    DuplicateCandidate,
    WorkspaceRegisterPatientRequest,
    CreateWorkspaceEncounterRequest,
    ConvertOPDToIPDRequest,
    DischargeEncounterRequest,
    CompleteOPDRequest,
    CareTeamAssignRequest,
    ClinicalNoteCreateRequest,
    ClinicalNoteAmendRequest,
)


class RegistrationServiceMixin:
    db: Session

    def check_duplicate_patients(
        self,
        clinician: HealthcareProfessional,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        mrn: Optional[str] = None,
        date_of_birth: Optional[date] = None,
    ) -> List[DuplicateCandidate]:
        org_id = clinician.organization_id
        q = self.db.query(Patient).filter(
            Patient.is_deleted == False,
            (Patient.organization_id == org_id) | (Patient.organization_id == None),
        )
        candidates: List[DuplicateCandidate] = []
        seen: set[int] = set()

        if mrn and mrn.strip():
            for p in q.filter(Patient.mrn.ilike(mrn.strip())).all():
                seen.add(p.id)
                candidates.append(DuplicateCandidate(id=p.id, mrn=p.mrn, name=p.name, age=p.age, gender=p.gender, phone=p.phone, date_of_birth=p.date_of_birth, match_reason="Exact MRN match"))

        if phone and len(re.sub(r"\D", "", phone)) >= 7:
            digits = re.sub(r"\D", "", phone)[-8:]
            for p in q.filter(Patient.phone.ilike(f"%{digits}%")).all():
                if p.id not in seen:
                    seen.add(p.id)
                    candidates.append(DuplicateCandidate(id=p.id, mrn=p.mrn, name=p.name, age=p.age, gender=p.gender, phone=p.phone, date_of_birth=p.date_of_birth, match_reason="Phone number match"))

        if name and len(name.strip()) >= 3:
            norm = name.strip().lower()
            for p in q.filter(Patient.name.ilike(f"%{name.strip()}%")).all():
                if p.id not in seen and (p.name.strip().lower() == norm or (date_of_birth and p.date_of_birth == date_of_birth)):
                    seen.add(p.id)
                    candidates.append(DuplicateCandidate(id=p.id, mrn=p.mrn, name=p.name, age=p.age, gender=p.gender, phone=p.phone, date_of_birth=p.date_of_birth, match_reason="Name / DOB match"))

        return candidates

    def _generate_unique_mrn(self, org_id: Optional[int]) -> str:
        year = date.today().year
        count = self.db.query(Patient).count() + 1
        while True:
            candidate = f"MRN-{year}-{count:04d}"
            if not self.db.query(Patient).filter(Patient.mrn == candidate).first():
                return candidate
            count += 1

    def register_patient_or_encounter(
        self,
        clinician: HealthcareProfessional,
        req: WorkspaceRegisterPatientRequest,
    ) -> Dict[str, Any]:
        # Scenario 2: Returning patient — attach new encounter without duplicating Patient!
        if req.existing_patient_mrn:
            patient = self._get_patient_by_ref(req.existing_patient_mrn)
            assert_patient_access(self.db, clinician, patient)
        else:
            # Scenario 13: Duplicate registration detection
            dupes = self.check_duplicate_patients(
                clinician=clinician,
                name=req.name,
                phone=req.phone,
                mrn=req.mrn,
                date_of_birth=req.date_of_birth,
            )
            if dupes and not req.confirm_not_duplicate:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "POTENTIAL_DUPLICATE_PATIENT",
                        "message": f"Found {len(dupes)} potential existing patient record(s). Select existing patient to add a new encounter, or set confirm_not_duplicate=true.",
                        "duplicates": [d.model_dump(mode="json") for d in dupes],
                    },
                )

            calc_age = req.age
            if calc_age is None and req.date_of_birth:
                calc_age = max(0, date.today().year - req.date_of_birth.year)
            if calc_age is None:
                calc_age = 0

            assigned_doc_id = req.assigned_physician_id or clinician.id
            mrn = req.mrn.strip() if req.mrn and req.mrn.strip() else self._generate_unique_mrn(clinician.organization_id)

            # Never fabricate diagnosis from registration! Unknown clinical background stays None.
            patient = Patient(
                mrn=mrn,
                name=req.name.strip(),
                age=calc_age,
                gender=req.gender,
                date_of_birth=req.date_of_birth,
                blood_group=req.blood_group,
                preferred_language=req.preferred_language,
                phone=req.phone,
                email=req.email,
                address=req.address,
                emergency_contact_name=req.emergency_contact_name,
                emergency_contact_phone=req.emergency_contact_phone,
                emergency_contact_relationship=req.emergency_contact_relationship,
                organization_id=clinician.organization_id,
                primary_physician_id=assigned_doc_id,
                primary_department_id=clinician.department_id,
                registration_source=req.registration_source,
                registration_status="ACTIVE",
                known_allergies=req.known_allergies,
                past_medical_history_summary=req.past_medical_history,
                past_surgical_history_summary=req.past_surgical_history,
                risk_factors_summary=req.risk_factors,
                data_source=req.data_source or "MANUAL_ENTRY",
            )
            self.db.add(patient)
            self.db.flush()

        encounter_dict = None
        if req.create_initial_encounter:
            enc_req = CreateWorkspaceEncounterRequest(
                encounter_mode=req.encounter_mode,
                department=req.department,
                assigned_physician_id=req.assigned_physician_id or clinician.id,
                reason_for_visit=req.reason_for_visit,
                chief_complaint=req.chief_complaint,
                visit_type=req.visit_type,
                referral_source=req.referral_source,
                follow_up_date=req.follow_up_date,
                admission_type=req.admission_type,
                ward=req.ward,
                room=req.room,
                bed=req.bed,
                initial_assessment=req.initial_assessment,
            )
            encounter_dict = self.create_encounter_for_patient(clinician, patient.mrn, enc_req, allow_new_assignment=True, commit=False)

            # Record existing home medications if explicitly supplied during registration
            if req.existing_medications and encounter_dict:
                for med in req.existing_medications:
                    if med.get("drug_name"):
                        self.db.add(Medication(
                            encounter_id=encounter_dict["id"],
                            drug_name=med["drug_name"],
                            dose=med.get("dose", "As directed"),
                            frequency=med.get("frequency", "OD"),
                            route=med.get("route", "Oral"),
                            status="continued",
                        ))

        self.db.commit()
        self.db.refresh(patient)
        self.audit.log(
            actor=clinician.display_name,
            action="register",
            entity_type="patient",
            entity_id=patient.id,
            description=f"Registered/updated patient {patient.mrn} ({req.encounter_mode})",
        )
        return {
            "patient": self._serialize_patient(patient),
            "encounter": encounter_dict,
        }

