"""
HIS Clinical Workspace Service — Implements:
- Physician login, session identity & role-scoped dashboard metrics
- Authorized Patient Directory with server-side pagination, search & multi-filter
- Duplicate-guarded Patient Registration + Existing-Patient Encounter Creation
- OPD Consultations, IPD Admissions, OPD-to-IPD Conversion (preserving original OPD!),
  Controlled Status Transitions, Discharge & Follow-up
- Many-to-many CareTeamAssignment management
- Patient 360° Overview, 31 Clinical Categories (Summary View + Detailed View),
  In-Patient Global Search, Manual Clinical Notes (11 templates + immutable amendments),
  and Longitudinal Patient Timeline + Numeric Trend Series.
"""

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
from app.services.audit_service import AuditService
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
    DatasetImportRecord,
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
    AdmitEncounterRequest,
    DischargeEncounterRequest,
    CompleteOPDRequest,
    CareTeamAssignRequest,
    ClinicalNoteCreateRequest,
    ClinicalNoteAmendRequest,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ClinicalWorkspaceService:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)

    # ------------------------------------------------------------------
    # Authentication & Profile
    # ------------------------------------------------------------------
    def list_demo_accounts(self) -> List[Dict[str, Any]]:
        if settings.ENVIRONMENT.lower() == "production":
            return []
        profs = (
            self.db.query(HealthcareProfessional)
            .filter(HealthcareProfessional.status == "ACTIVE", HealthcareProfessional.is_deleted == False)
            .order_by(HealthcareProfessional.id.asc())
            .all()
        )
        return [
            {
                "id": p.id,
                "username": p.username,
                "display_name": p.display_name,
                "professional_role": p.professional_role,
                "specialty": p.specialty,
                "department": p.department.name if p.department else "Cardiology",
                "is_researcher": p.is_researcher,
                "is_admin": p.is_admin,
            }
            for p in profs
        ]

    def login(self, username: str, demo_pin: Optional[str] = None) -> Dict[str, Any]:
        if settings.ENVIRONMENT.lower() == "production" and not demo_pin:
            raise HTTPException(status_code=401, detail="Credentials required in production")

        prof = (
            self.db.query(HealthcareProfessional)
            .filter(HealthcareProfessional.username == username.strip(), HealthcareProfessional.status == "ACTIVE")
            .first()
        )
        if not prof:
            raise HTTPException(status_code=401, detail=f"Clinician account '{username}' not found")

        if demo_pin and prof.demo_secret_hash:
            pin_h = hashlib.sha256(demo_pin.encode("utf-8")).hexdigest()
            if pin_h != prof.demo_secret_hash:
                raise HTTPException(status_code=401, detail="Invalid clinician credentials")

        token = create_physician_session(self.db, prof)
        self.audit.log(actor=prof.display_name, action="login", entity_type="clinician", entity_id=prof.id, description=f"Session opened for {prof.username}")
        return {
            "access_token": token,
            "token_type": "bearer",
            "clinician": self.build_clinician_profile(prof).model_dump(),
        }

    def build_clinician_profile(self, prof: HealthcareProfessional) -> ClinicianProfileResponse:
        allowed_pids = get_authorized_patient_ids(self.db, prof)
        enc_cnt = (
            self.db.query(CareTeamAssignment)
            .filter(CareTeamAssignment.professional_id == prof.id, CareTeamAssignment.status == "ACTIVE")
            .count()
        )
        org = self.db.query(Organization).filter_by(id=prof.organization_id).first()
        dept = self.db.query(Department).filter_by(id=prof.department_id).first() if prof.department_id else None
        return ClinicianProfileResponse(
            id=prof.id,
            professional_uid=prof.professional_uid,
            username=prof.username,
            display_name=prof.display_name,
            email=prof.email,
            organization_id=prof.organization_id,
            organization_name=org.name if org else "Cardiology Hospital",
            department_id=prof.department_id,
            department_name=dept.name if dept else "Cardiology",
            professional_role=prof.professional_role,
            specialty=prof.specialty,
            access_all_org_patients=prof.access_all_org_patients,
            is_researcher=prof.is_researcher,
            is_admin=prof.is_admin,
            review_responsibilities=prof.review_responsibilities or [],
            assigned_patients_count=len(allowed_pids),
            assigned_encounters_count=enc_cnt,
        )

    # ------------------------------------------------------------------
    # Physician Dashboard & Authorized Patient Directory
    # ------------------------------------------------------------------
    def get_dashboard(self, clinician: HealthcareProfessional) -> PhysicianDashboardResponse:
        allowed_pids = get_authorized_patient_ids(self.db, clinician)
        if not allowed_pids:
            return PhysicianDashboardResponse(
                clinician=self.build_clinician_profile(clinician),
                my_assigned_patients_count=0,
                active_ipd_admissions_count=0,
                todays_opd_consultations_count=0,
                scheduled_followups_count=0,
                pending_reviews_count=0,
                unresolved_discrepancies_count=0,
                recent_documents=[],
                recent_activity=[],
            )

        encs = (
            self.db.query(Encounter)
            .filter(Encounter.patient_id.in_(allowed_pids), Encounter.is_deleted == False)
            .all()
        )
        enc_ids = [e.id for e in encs]
        today = date.today()

        active_ipd = sum(
            1 for e in encs
            if e.encounter_type == "inpatient"
            and (e.clinical_status_code in {"ADMITTED", "UNDER_OBSERVATION", "DISCHARGE_PLANNED", "ADMISSION_PENDING"} or (e.status == "active" and e.clinical_status_code != "DISCHARGED"))
        )
        todays_opd = sum(
            1 for e in encs
            if e.encounter_type in {"outpatient_consultation", "outpatient", "follow_up"}
            and (e.admission_date == today or e.clinical_status_code in {"WAITING", "IN_CONSULTATION", "REGISTERED"})
        )
        followups = (
            self.db.query(OutpatientConsultation)
            .filter(OutpatientConsultation.encounter_id.in_(enc_ids), OutpatientConsultation.follow_up_date != None)
            .count()
            if enc_ids else 0
        )

        pending_reviews = (
            self.db.query(ClinicalFact)
            .filter(
                ClinicalFact.patient_id.in_(allowed_pids),
                ClinicalFact.human_review_status.in_(["PENDING_REVIEW", "CLARIFICATION_REQUIRED", "RE_REVIEW_REQUIRED"]),
                ClinicalFact.is_deleted == False,
            )
            .count()
        )
        discrepancies = (
            self.db.query(ClinicalFact)
            .filter(
                ClinicalFact.patient_id.in_(allowed_pids),
                ClinicalFact.is_conflicting == True,
                ClinicalFact.is_deleted == False,
            )
            .count()
        )

        recent_docs_rows = (
            self.db.query(Document)
            .filter(Document.encounter_id.in_(enc_ids), Document.is_deleted == False)
            .order_by(Document.created_at.desc())
            .limit(6)
            .all()
            if enc_ids else []
        )
        recent_docs = [
            {
                "id": d.id,
                "file_name": d.file_name,
                "encounter_id": d.encounter_id,
                "patient_mrn": d.encounter.patient.mrn if d.encounter and d.encounter.patient else "",
                "processing_status": d.processing_status,
                "created_at": d.created_at.isoformat(),
            }
            for d in recent_docs_rows
        ]

        logs = self.db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(8).all()
        recent_act = [
            {
                "id": l.id,
                "actor": l.actor,
                "action": l.action,
                "entity_type": l.entity_type,
                "description": l.description,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]

        return PhysicianDashboardResponse(
            clinician=self.build_clinician_profile(clinician),
            my_assigned_patients_count=len(allowed_pids),
            active_ipd_admissions_count=active_ipd,
            todays_opd_consultations_count=todays_opd,
            scheduled_followups_count=followups,
            pending_reviews_count=pending_reviews,
            unresolved_discrepancies_count=discrepancies,
            recent_documents=recent_docs,
            recent_activity=recent_act,
        )

    def list_directory_patients(
        self,
        clinician: HealthcareProfessional,
        search: Optional[str] = None,
        scope: str = "all",  # all | my | active_ipd | opd | discharged | followup | pending_review
        department: Optional[str] = None,
        data_source: Optional[str] = None,
        has_documents: Optional[bool] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> DirectoryPatientsResponse:
        allowed_pids = get_authorized_patient_ids(self.db, clinician)
        if not allowed_pids:
            return DirectoryPatientsResponse(items=[], total=0, page=page, page_size=page_size, has_next=False)

        q = self.db.query(Patient).filter(Patient.id.in_(allowed_pids), Patient.is_deleted == False)
        if data_source:
            q = q.filter(Patient.data_source == data_source)
        if scope == "my":
            q = q.filter(Patient.primary_physician_id == clinician.id)

        if search and search.strip():
            term = f"%{search.strip()}%"
            matching_enc_pids = [
                r[0] for r in self.db.query(Encounter.patient_id).filter(
                    Encounter.patient_id.in_(allowed_pids),
                    or_(
                        Encounter.primary_diagnosis.ilike(term),
                        Encounter.reason_for_visit.ilike(term),
                        Encounter.chief_complaint.ilike(term),
                    ),
                ).all()
            ]
            q = q.filter(
                or_(
                    Patient.mrn.ilike(term),
                    Patient.name.ilike(term),
                    Patient.phone.ilike(term),
                    Patient.external_source_id.ilike(term),
                    Patient.id.in_(matching_enc_pids),
                )
            )

        patients = q.order_by(Patient.updated_at.desc(), Patient.id.desc()).all()
        items: List[DirectoryPatientItem] = []

        for p in patients:
            encs = sorted(
                [e for e in p.encounters if not e.is_deleted],
                key=lambda x: (x.admission_date, x.id),
                reverse=True,
            )
            latest = encs[0] if encs else None
            enc_mode = "IPD" if (latest and latest.encounter_type == "inpatient") else ("OPD" if latest else None)
            enc_status = (latest.clinical_status_code or latest.status) if latest else None

            if department and latest and latest.department.lower() != department.lower():
                continue
            if scope == "active_ipd" and not (enc_mode == "IPD" and enc_status not in {"DISCHARGED", "CANCELLED", "discharged"}):
                continue
            if scope == "opd" and enc_mode != "OPD":
                continue
            if scope == "discharged" and enc_status not in {"DISCHARGED", "discharged"}:
                continue

            fu_date: Optional[date] = None
            ward_bed: Optional[str] = None
            if latest:
                opd_rec = self.db.query(OutpatientConsultation).filter_by(encounter_id=latest.id).first()
                if opd_rec and opd_rec.follow_up_date:
                    fu_date = opd_rec.follow_up_date
                ipd_rec = self.db.query(InpatientAdmission).filter_by(encounter_id=latest.id).first()
                if ipd_rec and ipd_rec.ward:
                    ward_bed = f"{ipd_rec.ward} / {ipd_rec.bed or ''}".strip(" /")

            if scope == "followup" and not (fu_date or (latest and latest.encounter_type == "follow_up")):
                continue

            doc_cnt = sum(len(e.documents) for e in encs)
            if has_documents is True and doc_cnt == 0:
                continue
            if has_documents is False and doc_cnt > 0:
                continue

            pend_cnt = (
                self.db.query(ClinicalFact)
                .filter(
                    ClinicalFact.patient_id == p.id,
                    ClinicalFact.human_review_status.in_(["PENDING_REVIEW", "CLARIFICATION_REQUIRED", "RE_REVIEW_REQUIRED"]),
                    ClinicalFact.is_deleted == False,
                )
                .count()
            )
            if scope == "pending_review" and pend_cnt == 0:
                continue

            rev_st = "PENDING_REVIEW" if pend_cnt > 0 else ("COMPLETED" if doc_cnt > 0 else "NOT_REVIEWED")
            assigned_doc = None
            if latest and latest.admitting_doctor:
                assigned_doc = latest.admitting_doctor
            elif p.primary_physician_id:
                pr = self.db.query(HealthcareProfessional).filter_by(id=p.primary_physician_id).first()
                assigned_doc = pr.display_name if pr else None

            items.append(DirectoryPatientItem(
                id=p.id,
                mrn=p.mrn,
                name=p.name,
                age=p.age,
                gender=p.gender,
                data_source=p.data_source or "SYNTHETIC",
                external_source_id=p.external_source_id,
                latest_encounter_id=latest.id if latest else None,
                encounter_type=enc_mode,
                clinical_reason=(latest.reason_for_visit or latest.primary_diagnosis or latest.chief_complaint) if latest else None,
                assigned_physician=assigned_doc,
                department=latest.department if latest else "Cardiology",
                last_updated=latest.updated_at if latest else p.updated_at,
                encounter_status=enc_status,
                review_status=rev_st,
                document_count=doc_cnt,
                ward_bed=ward_bed,
                follow_up_date=fu_date,
            ))

        total = len(items)
        start = (page - 1) * page_size
        paged = items[start : start + page_size]
        return DirectoryPatientsResponse(
            items=paged,
            total=total,
            page=page,
            page_size=page_size,
            has_next=(start + page_size) < total,
        )

    # ------------------------------------------------------------------
    # Duplicate Check & Patient Registration (Scenarios 1, 2, 3, 13)
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # OPD, IPD, OPD-to-IPD Conversion, Discharge, Complete & Care Team
    # ------------------------------------------------------------------
    def _get_patient_by_ref(self, patient_ref: str) -> Patient:
        q = self.db.query(Patient).filter(Patient.is_deleted == False)
        if str(patient_ref).isdigit():
            pat = q.filter(Patient.id == int(patient_ref)).first()
        else:
            pat = q.filter(Patient.mrn == patient_ref).first()
        if not pat:
            raise HTTPException(status_code=404, detail=f"Patient '{patient_ref}' not found")
        return pat

    def _get_encounter_or_404(self, encounter_id: int) -> Encounter:
        enc = self.db.query(Encounter).filter(Encounter.id == encounter_id, Encounter.is_deleted == False).first()
        if not enc:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")
        return enc

    def create_encounter_for_patient(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        req: CreateWorkspaceEncounterRequest,
        allow_new_assignment: bool = False,
        commit: bool = True,
    ) -> Dict[str, Any]:
        patient = self._get_patient_by_ref(patient_ref)
        if not allow_new_assignment:
            assert_patient_access(self.db, clinician, patient)

        now = _utcnow()
        start_dt = req.start_date or date.today()
        assigned_id = req.assigned_physician_id or clinician.id
        assigned_prof = self.db.query(HealthcareProfessional).filter_by(id=assigned_id).first() or clinician
        is_ipd = req.encounter_mode.upper() == "IPD"

        enc = Encounter(
            patient_id=patient.id,
            organization_id=clinician.organization_id,
            department_id=clinician.department_id,
            primary_physician_id=assigned_prof.id,
            admission_date=start_dt,
            status="active",
            encounter_type="inpatient" if is_ipd else ("follow_up" if req.visit_type == "FOLLOW_UP" else "outpatient_consultation"),
            primary_diagnosis=req.documented_diagnosis,
            admitting_doctor=assigned_prof.display_name,
            department=req.department,
            reason_for_visit=req.reason_for_visit,
            chief_complaint=req.chief_complaint,
            clinical_status_code="ADMITTED" if is_ipd else "REGISTERED",
            started_at=now,
            data_source=patient.data_source or "MANUAL_ENTRY",
        )
        self.db.add(enc)
        self.db.flush()

        # Assign both target physician and creating clinician if distinct
        for p_id, role_lbl in {(assigned_prof.id, "primary_treating"), (clinician.id, "admitting" if is_ipd else "consulting")}:
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=patient.id,
                encounter_id=enc.id,
                professional_id=p_id,
                role_in_encounter=role_lbl,
                access_scope="FULL_CLINICAL",
                assigned_at=now,
                status="ACTIVE",
            ))

        if is_ipd:
            self.db.add(InpatientAdmission(
                admission_uid=f"ADM-{uuid.uuid4().hex[:8].upper()}",
                encounter_id=enc.id,
                admission_datetime=now,
                admission_type=req.admission_type,
                reason_for_admission=req.reason_for_visit or req.chief_complaint,
                referring_physician=req.referring_physician,
                admitting_physician_id=clinician.id,
                treating_physician_id=assigned_prof.id,
                ward=req.ward or "Cardiology Ward A",
                room=req.room,
                bed=req.bed or "Bed-01",
                initial_assessment=req.initial_assessment,
                admission_status="ADMITTED",
            ))
        else:
            self.db.add(OutpatientConsultation(
                consultation_uid=f"OPD-{uuid.uuid4().hex[:8].upper()}",
                encounter_id=enc.id,
                consultation_datetime=now,
                visit_type=req.visit_type,
                consulting_physician_id=assigned_prof.id,
                referral_source=req.referral_source,
                chief_complaints=req.chief_complaint,
                consultation_reason=req.reason_for_visit,
                vitals_json=req.vitals_json,
                clinical_assessment=req.clinical_assessment,
                documented_diagnosis=req.documented_diagnosis,
                treatment_advice=req.treatment_advice,
                follow_up_date=req.follow_up_date,
                visit_status="REGISTERED",
            ))

        self.db.add(TimelineEvent(
            encounter_id=enc.id,
            event_datetime=now,
            event_type="admission",
            title=f"{'IPD Admission' if is_ipd else 'OPD Consultation'} Created",
            description=req.reason_for_visit or req.chief_complaint or req.department,
        ))
        if commit:
            self.db.commit()
        else:
            self.db.flush()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def convert_opd_to_ipd(
        self,
        clinician: HealthcareProfessional,
        opd_encounter_id: int,
        req: ConvertOPDToIPDRequest,
    ) -> Dict[str, Any]:
        """
        Section 11 & Scenario 4: OPD-to-IPD Conversion.
        1. Preserves original OPD encounter intact (never overwrites encounter_type!).
        2. Creates a NEW separate IPD encounter linked via `referring_encounter_id`.
        3. Retains permanent patient ID & copies CareTeam access without duplicating OPD clinical events.
        """
        opd_enc = self._get_encounter_or_404(opd_encounter_id)
        assert_encounter_access(self.db, clinician, opd_enc)
        if opd_enc.encounter_type == "inpatient":
            raise HTTPException(status_code=400, detail="Encounter is already an inpatient admission.")
        if (opd_enc.clinical_status_code or "") in {"CONVERTED_TO_IPD", "COMPLETED", "CANCELLED"}:
            raise HTTPException(
                status_code=409,
                detail=f"OPD encounter in terminal status '{opd_enc.clinical_status_code}' cannot be converted to IPD.",
            )

        now = _utcnow()
        opd_rec = self.db.query(OutpatientConsultation).filter_by(encounter_id=opd_enc.id).first()
        if opd_rec:
            opd_rec.visit_status = "CONVERTED_TO_IPD"
        opd_enc.clinical_status_code = "CONVERTED_TO_IPD"
        opd_enc.status = "discharged"
        opd_enc.ended_at = now

        treating_id = req.treating_physician_id or opd_enc.primary_physician_id or clinician.id
        treating_prof = self.db.query(HealthcareProfessional).filter_by(id=treating_id).first() or clinician

        ipd_enc = Encounter(
            patient_id=opd_enc.patient_id,
            organization_id=opd_enc.organization_id or clinician.organization_id,
            department_id=opd_enc.department_id or clinician.department_id,
            primary_physician_id=treating_prof.id,
            referring_encounter_id=opd_enc.id,  # Explicit OPD -> IPD linkage!
            admission_date=date.today(),
            status="active",
            encounter_type="inpatient",
            primary_diagnosis=opd_enc.primary_diagnosis,
            admitting_doctor=treating_prof.display_name,
            department=opd_enc.department,
            reason_for_visit=req.reason_for_admission,
            chief_complaint=opd_enc.chief_complaint,
            clinical_status_code="ADMITTED",
            started_at=now,
            data_source=opd_enc.data_source,
        )
        self.db.add(ipd_enc)
        self.db.flush()

        self.db.add(InpatientAdmission(
            admission_uid=f"ADM-{uuid.uuid4().hex[:8].upper()}",
            encounter_id=ipd_enc.id,
            admission_datetime=now,
            admission_type=req.admission_type,
            reason_for_admission=req.reason_for_admission,
            referring_physician=opd_enc.admitting_doctor,
            admitting_physician_id=clinician.id,
            treating_physician_id=treating_prof.id,
            ward=req.ward,
            room=req.room,
            bed=req.bed,
            initial_assessment=req.initial_assessment,
            admission_status="ADMITTED",
        ))

        # Copy active care team members to new IPD encounter
        existing_team = self.db.query(CareTeamAssignment).filter_by(encounter_id=opd_enc.id, status="ACTIVE").all()
        seen_profs = set()
        for ct in existing_team:
            seen_profs.add(ct.professional_id)
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=ipd_enc.patient_id,
                encounter_id=ipd_enc.id,
                professional_id=ct.professional_id,
                role_in_encounter=ct.role_in_encounter,
                access_scope=ct.access_scope,
                assigned_at=now,
                status="ACTIVE",
            ))
        if clinician.id not in seen_profs:
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=ipd_enc.patient_id,
                encounter_id=ipd_enc.id,
                professional_id=clinician.id,
                role_in_encounter="admitting",
                access_scope="FULL_CLINICAL",
                assigned_at=now,
                status="ACTIVE",
            ))

        self.db.add(TimelineEvent(
            encounter_id=ipd_enc.id,
            event_datetime=now,
            event_type="admission",
            title=f"Admitted from OPD Encounter #{opd_enc.id}",
            description=f"{req.reason_for_admission} ({req.ward} / {req.bed})",
        ))
        self.db.commit()
        self.db.refresh(opd_enc)
        self.db.refresh(ipd_enc)
        self.audit.log(
            actor=clinician.display_name,
            action="convert_opd_to_ipd",
            entity_type="encounter",
            entity_id=ipd_enc.id,
            description=f"Converted OPD #{opd_enc.id} to linked IPD #{ipd_enc.id}",
        )
        return {
            "preserved_opd_encounter": self._serialize_encounter(opd_enc),
            "new_ipd_encounter": self._serialize_encounter(ipd_enc),
        }

    def discharge_inpatient(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: DischargeEncounterRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        now = _utcnow()
        d_date = req.discharge_date or date.today()

        curr_code = enc.clinical_status_code or "ADMITTED"
        if enc.encounter_type != "inpatient":
            raise HTTPException(status_code=400, detail="Only inpatient encounters can be discharged.")
        if "DISCHARGED" not in IPD_TRANSITIONS.get(curr_code, set()):
            raise HTTPException(status_code=409, detail=f"Invalid IPD transition from {curr_code} to DISCHARGED")

        enc.discharge_date = d_date
        enc.status = "discharged"
        enc.clinical_status_code = "DISCHARGED"
        enc.ended_at = now

        adm = self.db.query(InpatientAdmission).filter_by(encounter_id=enc.id).first()
        if adm:
            adm.admission_status = "DISCHARGED"
            adm.discharge_condition = req.discharge_condition
            adm.discharge_advice = req.discharge_advice
            adm.follow_up_date = req.follow_up_date
            adm.discharged_at = now

        self.db.add(TimelineEvent(
            encounter_id=enc.id,
            event_datetime=now,
            event_type="discharge",
            title="Inpatient Discharged",
            description=f"Condition: {req.discharge_condition}. {req.discharge_advice or ''}".strip(),
        ))
        self.db.commit()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def complete_opd_consultation(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: CompleteOPDRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        now = _utcnow()

        opd = self.db.query(OutpatientConsultation).filter_by(encounter_id=enc.id).first()
        if opd:
            curr = opd.visit_status or "REGISTERED"
            target = req.visit_status
            if curr == "CONVERTED_TO_IPD":
                raise HTTPException(status_code=409, detail="OPD encounter already converted to IPD; it is read-only.")
            if curr != target and target not in OPD_TRANSITIONS.get(curr, set()):
                # Allow direct REGISTERED -> COMPLETED for single-step outpatient consult sign-off
                if not (curr == "REGISTERED" and target == "COMPLETED"):
                    raise HTTPException(status_code=400, detail=f"Invalid OPD status transition {curr} -> {target}")
            opd.visit_status = target
            if req.clinical_assessment is not None:
                opd.clinical_assessment = req.clinical_assessment
            if req.documented_diagnosis is not None:
                opd.documented_diagnosis = req.documented_diagnosis
                enc.primary_diagnosis = req.documented_diagnosis
            if req.treatment_advice is not None:
                opd.treatment_advice = req.treatment_advice
            if req.follow_up_date is not None:
                opd.follow_up_date = req.follow_up_date

        enc.clinical_status_code = req.visit_status
        if req.visit_status == "COMPLETED":
            enc.status = "discharged"
            enc.ended_at = now

        self.db.commit()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def assign_care_team_member(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: CareTeamAssignRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)

        target_prof = self.db.query(HealthcareProfessional).filter_by(id=req.professional_id, status="ACTIVE").first()
        if not target_prof:
            raise HTTPException(status_code=404, detail=f"HealthcareProfessional {req.professional_id} not found")
        if target_prof.organization_id != clinician.organization_id:
            raise HTTPException(status_code=403, detail="Cannot assign clinician from a different organization")

        existing = (
            self.db.query(CareTeamAssignment)
            .filter_by(encounter_id=enc.id, professional_id=target_prof.id, status="ACTIVE")
            .first()
        )
        if existing:
            existing.role_in_encounter = req.role_in_encounter
            existing.access_scope = req.access_scope
            existing.review_responsibility = req.review_responsibility
            self.db.commit()
            return self._serialize_assignment(existing)

        cta = CareTeamAssignment(
            assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
            patient_id=enc.patient_id,
            encounter_id=enc.id,
            professional_id=target_prof.id,
            role_in_encounter=req.role_in_encounter,
            access_scope=req.access_scope,
            review_responsibility=req.review_responsibility,
            assigned_at=_utcnow(),
            status="ACTIVE",
        )
        self.db.add(cta)
        self.db.commit()
        self.db.refresh(cta)
        return self._serialize_assignment(cta)

    def list_care_team(self, clinician: HealthcareProfessional, encounter_id: int) -> List[Dict[str, Any]]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        rows = self.db.query(CareTeamAssignment).filter_by(encounter_id=enc.id, status="ACTIVE").all()
        return [self._serialize_assignment(r) for r in rows]

    # ------------------------------------------------------------------
    # Manual Clinical Note Entry & Amendments (Section 21)
    # ------------------------------------------------------------------
    def create_clinical_note(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: ClinicalNoteCreateRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        tmpl = next((t for t in CLINICAL_NOTE_TEMPLATES if t["code"] == req.template_type), CLINICAL_NOTE_TEMPLATES[2])
        cat_code = (req.master_category or tmpl["default_category"]).upper()
        ev_dt = req.event_datetime or _utcnow()

        note = ClinicalNoteEntry(
            note_uid=f"NOTE-{uuid.uuid4().hex[:10].upper()}",
            patient_id=enc.patient_id,
            encounter_id=enc.id,
            author_id=clinician.id,
            author_name=clinician.display_name,
            professional_role=clinician.professional_role,
            department=clinician.department.name if clinician.department else "Cardiology",
            template_type=req.template_type,
            master_category=cat_code,
            title=req.title,
            content=req.content,
            structured_sections=req.structured_sections,
            event_datetime=ev_dt,
            note_status="FINALIZED" if req.finalize else "DRAFT",
            version=1,
        )
        self.db.add(note)
        self.db.commit()
        self.db.refresh(note)
        return self._serialize_note(note)

    def amend_clinical_note(
        self,
        clinician: HealthcareProfessional,
        note_id: int,
        req: ClinicalNoteAmendRequest,
    ) -> Dict[str, Any]:
        orig = self.db.query(ClinicalNoteEntry).filter_by(id=note_id, is_deleted=False).first()
        if not orig:
            raise HTTPException(status_code=404, detail=f"ClinicalNoteEntry {note_id} not found")
        enc = self._get_encounter_or_404(orig.encounter_id)
        assert_encounter_access(self.db, clinician, enc)

        # Finalized notes are never mutated — mark AMENDED and insert new version linked to parent!
        orig.note_status = "AMENDED"
        amended = ClinicalNoteEntry(
            note_uid=f"NOTE-{uuid.uuid4().hex[:10].upper()}",
            patient_id=orig.patient_id,
            encounter_id=orig.encounter_id,
            author_id=clinician.id,
            author_name=clinician.display_name,
            professional_role=clinician.professional_role,
            department=clinician.department.name if clinician.department else orig.department,
            template_type=orig.template_type,
            master_category=orig.master_category,
            title=f"{orig.title} (Amendment v{orig.version + 1})",
            content=req.content,
            structured_sections=req.structured_sections or orig.structured_sections,
            event_datetime=_utcnow(),
            note_status="FINALIZED",
            version=orig.version + 1,
            parent_note_id=orig.id,
            amendment_reason=req.amendment_reason,
        )
        self.db.add(amended)
        self.db.commit()
        self.db.refresh(amended)
        return self._serialize_note(amended)

    def list_encounter_notes(self, clinician: HealthcareProfessional, encounter_id: int) -> List[Dict[str, Any]]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        notes = (
            self.db.query(ClinicalNoteEntry)
            .filter_by(encounter_id=enc.id, is_deleted=False)
            .order_by(ClinicalNoteEntry.created_at.desc())
            .all()
        )
        return [self._serialize_note(n) for n in notes]

    # ------------------------------------------------------------------
    # Patient 360° Workspace: Overview, 31 Categories, Global Search & Longitudinal Trends
    # ------------------------------------------------------------------
    def get_patient_360_overview(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        encounter_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        patient = self._get_patient_by_ref(patient_ref)
        assert_patient_access(self.db, clinician, patient)

        encs = sorted(
            [e for e in patient.encounters if not e.is_deleted],
            key=lambda x: (x.admission_date, x.id),
            reverse=True,
        )
        curr_enc = next((e for e in encs if e.id == encounter_id), encs[0] if encs else None)

        all_facts = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.patient_id == patient.id, ClinicalFact.is_deleted == False)
            .order_by(ClinicalFact.clinical_event_date.desc().nullslast(), ClinicalFact.id.desc())
            .all()
        )
        curr_facts = [f for f in all_facts if curr_enc and f.encounter_id == curr_enc.id]

        # Latest dated measurements across key cardiology markers (always showing date, unit, source!)
        key_metrics = ["Blood Pressure", "Heart Rate", "SpO2", "LVEF", "Troponin I", "Serum Creatinine", "LDL Cholesterol", "Serum Cholesterol", "HbA1c"]
        latest_measurements: List[Dict[str, Any]] = []
        for km in key_metrics:
            match = next((f for f in all_facts if (f.normalized_term or f.fact_label).lower() == km.lower()), None)
            if match:
                latest_measurements.append({
                    "metric": km,
                    "value": match.reviewed_value or match.original_value,
                    "unit": match.original_unit,
                    "date": match.clinical_event_date.strftime("%Y-%m-%d") if match.clinical_event_date else None,
                    "encounter_id": match.encounter_id,
                    "is_current_encounter": bool(curr_enc and match.encounter_id == curr_enc.id),
                    "document_id": match.document_id,
                    "review_status": match.human_review_status,
                })

        # Category availability summary
        populated_codes = {f.master_category for f in curr_facts}
        notes_cnt = self.db.query(ClinicalNoteEntry).filter_by(patient_id=patient.id, is_deleted=False).count()
        pending_rev = sum(1 for f in curr_facts if f.human_review_status in {"PENDING_REVIEW", "CLARIFICATION_REQUIRED", "RE_REVIEW_REQUIRED"})

        return {
            "patient": self._serialize_patient(patient),
            "current_encounter": self._serialize_encounter(curr_enc) if curr_enc else None,
            "encounters": [self._serialize_encounter(e) for e in encs],
            "latest_measurements": latest_measurements,
            "populated_master_categories": sorted(populated_codes),
            "pending_reviews_count": pending_rev,
            "clinical_notes_count": notes_cnt,
            "care_team": self.list_care_team(clinician, curr_enc.id) if curr_enc else [],
        }

    def get_patient_360_categories(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        encounter_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Sections 14-16: Return all 31 Patient 360° categories with BOTH Summary View and Detailed View.
        Empty categories explicitly return `"No information documented for the selected encounter."`
        without generating filler narrative.
        """
        patient = self._get_patient_by_ref(patient_ref)
        assert_patient_access(self.db, clinician, patient)

        encs = sorted([e for e in patient.encounters if not e.is_deleted], key=lambda x: (x.admission_date, x.id), reverse=True)
        curr_enc = next((e for e in encs if e.id == encounter_id), encs[0] if encs else None)
        if not curr_enc:
            return [
                {
                    **cat,
                    "has_data": False,
                    "document_count": 0,
                    "fact_count": 0,
                    "pending_review_count": 0,
                    "conflicting_count": 0,
                    "summary_text": "No information documented for the selected encounter.",
                    "detailed_records": [],
                }
                for cat in PATIENT_360_CATEGORIES
            ]

        enc_facts = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.encounter_id == curr_enc.id, ClinicalFact.is_deleted == False)
            .order_by(ClinicalFact.clinical_event_date.desc().nullslast(), ClinicalFact.id.asc())
            .all()
        )
        enc_notes = (
            self.db.query(ClinicalNoteEntry)
            .filter(ClinicalNoteEntry.encounter_id == curr_enc.id, ClinicalNoteEntry.is_deleted == False)
            .all()
        )
        enc_docs = [d for d in curr_enc.documents if not d.is_deleted]

        results: List[Dict[str, Any]] = []
        for cat in PATIENT_360_CATEGORIES:
            cid = cat["id"]
            codes = cat.get("master_codes", [])
            f_filter = cat.get("fact_filter")

            matched = [f for f in enc_facts if f.master_category in codes]
            if f_filter == "ecg":
                matched = [f for f in matched if "ecg" in f.fact_label.lower() or "ecg" in f.original_text.lower() or "st " in f.fact_label.lower()]
            elif f_filter == "echo":
                matched = [f for f in matched if "lvef" in f.fact_label.lower() or "echo" in f.original_text.lower()]
            elif f_filter == "other_cardiac":
                matched = [f for f in matched if not ("ecg" in f.fact_label.lower() or "lvef" in f.fact_label.lower())]
            elif f_filter == "surgical":
                matched = [f for f in matched if f.fact_type == "procedure" or "surg" in f.original_text.lower() or "cabg" in f.original_text.lower()]
            elif f_filter == "medical":
                matched = [f for f in matched if f.fact_type != "procedure"]

            cat_notes = [n for n in enc_notes if n.master_category in codes]
            doc_ids = {f.document_id for f in matched}
            pend = sum(1 for f in matched if f.human_review_status in {"PENDING_REVIEW", "CLARIFICATION_REQUIRED", "RE_REVIEW_REQUIRED"})
            conf = sum(1 for f in matched if f.is_conflicting)

            # Special structural categories
            if cid == "demographics":
                has_data = True
                summary_txt = f"{patient.name} ({patient.mrn}), {patient.age}y {patient.gender}. Provenance: {patient.data_source}."
                details = [{"id": patient.id, "label": "Demographics", "value": summary_txt, "source": "Patient Registry", "review_status": "ACCEPTED"}]
            elif cid == "encounter_history":
                has_data = len(encs) > 0
                summary_txt = f"{len(encs)} authorized encounter(s) on record." if has_data else "No information documented for the selected encounter."
                details = [{"id": e.id, "label": e.encounter_type, "value": f"{e.admission_date} — {e.reason_for_visit or e.primary_diagnosis or e.status}", "source": f"Encounter #{e.id}", "review_status": e.clinical_status_code or e.status} for e in encs]
            elif cid == "clinical_documents":
                has_data = len(enc_docs) > 0
                summary_txt = f"{len(enc_docs)} source document(s) uploaded for Encounter #{curr_enc.id}." if has_data else "No information documented for the selected encounter."
                details = [{"id": d.id, "label": d.file_name, "value": d.processing_status, "source": d.file_type.upper(), "review_status": d.review_status} for d in enc_docs]
            else:
                has_data = len(matched) > 0 or len(cat_notes) > 0
                if not has_data:
                    summary_txt = "No information documented for the selected encounter."
                else:
                    parts = [
                        f"• {f.fact_label}: {f.reviewed_value or f.original_value or f.original_text} {f.original_unit or ''} [{f.clinical_event_status}] (Doc #{f.document_id})"
                        for f in matched[:6]
                    ]
                    for n in cat_notes[:3]:
                        parts.append(f"• Note ({n.professional_role}): {n.title} — {n.content[:120]}")
                    summary_txt = "\n".join(parts)

                details = [
                    {
                        "id": f.id,
                        "fact_uid": f.fact_uid,
                        "label": f.fact_label,
                        "original_text": f.original_text,
                        "value": f.reviewed_value or f.original_value,
                        "original_value": f.original_value,
                        "unit": f.original_unit,
                        "date": f.clinical_event_date.strftime("%Y-%m-%d") if f.clinical_event_date else None,
                        "document_id": f.document_id,
                        "author": f.source_author,
                        "department": f.department,
                        "clinical_status": f.clinical_event_status,
                        "verification_status": f.verification_status,
                        "review_status": f.human_review_status,
                        "is_conflicting": f.is_conflicting,
                    }
                    for f in matched
                ]

            results.append({
                **cat,
                "has_data": has_data,
                "document_count": len(enc_docs) if cid == "clinical_documents" else len(doc_ids),
                "fact_count": len(matched) + len(cat_notes),
                "pending_review_count": pend,
                "conflicting_count": conf,
                "summary_text": summary_txt,
                "detailed_records": details,
            })
        return results

    def search_within_patient(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        query: str,
    ) -> List[Dict[str, Any]]:
        """Section 35: Authorized search across structured facts, original document text, medications, notes & AI summaries."""
        patient = self._get_patient_by_ref(patient_ref)
        assert_patient_access(self.db, clinician, patient)
        q_str = (query or "").strip()
        if not q_str:
            return []
        term = f"%{q_str}%"
        hits: List[Dict[str, Any]] = []

        # 1. Structured Clinical Facts
        facts = (
            self.db.query(ClinicalFact)
            .filter(
                ClinicalFact.patient_id == patient.id,
                ClinicalFact.is_deleted == False,
                or_(ClinicalFact.fact_label.ilike(term), ClinicalFact.original_text.ilike(term), ClinicalFact.original_value.ilike(term)),
            )
            .limit(30)
            .all()
        )
        for f in facts:
            hits.append({
                "kind": "STRUCTURED_FACT",
                "is_ai_summary": False,
                "category": f.master_category,
                "snippet": f"{f.fact_label}: {f.reviewed_value or f.original_value or f.original_text} {f.original_unit or ''}".strip(),
                "date": f.clinical_event_date.strftime("%Y-%m-%d") if f.clinical_event_date else None,
                "encounter_id": f.encounter_id,
                "document_id": f.document_id,
                "review_status": f.human_review_status,
            })

        # 2. Raw Document Text
        enc_ids = [e.id for e in patient.encounters if not e.is_deleted]
        if enc_ids:
            docs = (
                self.db.query(Document)
                .filter(Document.encounter_id.in_(enc_ids), Document.is_deleted == False, Document.raw_text.ilike(term))
                .limit(15)
                .all()
            )
            for d in docs:
                idx = (d.raw_text or "").lower().find(q_str.lower())
                excerpt = (d.raw_text or "")[max(0, idx - 40) : idx + 120].replace("\n", " ")
                hits.append({
                    "kind": "ORIGINAL_DOCUMENT_TEXT",
                    "is_ai_summary": False,
                    "category": "clinical_documents",
                    "snippet": excerpt,
                    "date": d.document_date.isoformat() if d.document_date else None,
                    "encounter_id": d.encounter_id,
                    "document_id": d.id,
                    "review_status": d.review_status,
                })

        # 3. Manual Clinical Notes
        notes = (
            self.db.query(ClinicalNoteEntry)
            .filter(
                ClinicalNoteEntry.patient_id == patient.id,
                ClinicalNoteEntry.is_deleted == False,
                or_(ClinicalNoteEntry.title.ilike(term), ClinicalNoteEntry.content.ilike(term)),
            )
            .limit(15)
            .all()
        )
        for n in notes:
            hits.append({
                "kind": "CLINICAL_NOTE",
                "is_ai_summary": False,
                "category": n.master_category,
                "snippet": f"{n.title}: {n.content[:140]}",
                "date": n.event_datetime.strftime("%Y-%m-%d"),
                "encounter_id": n.encounter_id,
                "document_id": None,
                "review_status": n.note_status,
            })

        # 4. AI-Generated Summaries (explicitly identified as AI-generated!)
        ai_sums = (
            self.db.query(ClinicalReportSummary)
            .filter(ClinicalReportSummary.patient_id == patient.id, ClinicalReportSummary.summary_text.ilike(term))
            .limit(10)
            .all()
        )
        for s in ai_sums:
            hits.append({
                "kind": "AI_GENERATED_SUMMARY",
                "is_ai_summary": True,
                "category": s.scope_key,
                "snippet": f"[AI-GENERATED SUMMARY] {s.summary_text[:140]}",
                "date": s.created_at.strftime("%Y-%m-%d"),
                "encounter_id": s.encounter_id,
                "document_id": s.document_id,
                "review_status": s.review_status,
            })

        return hits

    def get_longitudinal_record(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        mode: str = "complete",  # encounter | complete | investigations | medications | procedures | documents
        encounter_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Section 19: Chronological longitudinal timeline + real dated numeric trend series."""
        patient = self._get_patient_by_ref(patient_ref)
        assert_patient_access(self.db, clinician, patient)

        encs = sorted([e for e in patient.encounters if not e.is_deleted], key=lambda x: (x.admission_date, x.id), reverse=True)
        events: List[Dict[str, Any]] = []

        for e in encs:
            if mode == "encounter" and encounter_id and e.id != encounter_id:
                continue
            if mode in {"complete", "encounter"}:
                events.append({
                    "date": e.admission_date.isoformat(),
                    "type": "encounter",
                    "encounter_id": e.id,
                    "title": f"{'IPD Admission' if e.encounter_type == 'inpatient' else 'OPD Consultation'} ({e.clinical_status_code or e.status})",
                    "detail": e.reason_for_visit or e.primary_diagnosis or e.department,
                })
            if mode in {"complete", "documents"}:
                for d in e.documents:
                    if not d.is_deleted:
                        events.append({
                            "date": (d.clinical_event_date or d.document_date or e.admission_date).isoformat(),
                            "type": "document",
                            "encounter_id": e.id,
                            "title": f"Document: {d.file_name}",
                            "detail": f"{d.document_type or d.file_type} · {d.processing_status}",
                        })
            if mode in {"complete", "medications"}:
                for m in e.medications:
                    if not m.is_deleted:
                        events.append({
                            "date": (m.start_date or e.admission_date).isoformat(),
                            "type": "medication",
                            "encounter_id": e.id,
                            "title": f"Medication ({m.status}): {m.drug_name} {m.dose} {m.frequency}",
                            "detail": f"Route: {m.route}",
                        })

        facts = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.patient_id == patient.id, ClinicalFact.is_deleted == False)
            .order_by(ClinicalFact.clinical_event_date.asc().nullslast())
            .all()
        )
        for f in facts:
            if mode == "encounter" and encounter_id and f.encounter_id != encounter_id:
                continue
            if mode == "investigations" and f.master_category not in {"H", "I", "J", "G"}:
                continue
            if mode == "procedures" and f.master_category != "M":
                continue
            if mode in {"documents", "medications"} and f.master_category != "L":
                continue
            if f.clinical_event_date:
                events.append({
                    "date": f.clinical_event_date.strftime("%Y-%m-%d"),
                    "type": f.fact_type,
                    "encounter_id": f.encounter_id,
                    "title": f"[{f.master_category}] {f.fact_label}: {f.reviewed_value or f.original_value} {f.original_unit or ''}".strip(),
                    "detail": f"Status: {f.clinical_event_status} · Review: {f.human_review_status}",
                })

        events.sort(key=lambda x: x["date"], reverse=True)

        # Build authentic dated numeric trend series (never invent missing points; verify unit comparability!)
        trend_targets = ["LVEF", "Troponin I", "Serum Creatinine", "LDL Cholesterol", "Heart Rate", "HbA1c", "Blood Pressure"]
        trends: Dict[str, Dict[str, Any]] = {}
        for target in trend_targets:
            pts: List[Dict[str, Any]] = []
            units_seen: set[str] = set()
            for f in facts:
                lbl = (f.normalized_term or f.fact_label).strip()
                if lbl.lower() != target.lower() or not f.clinical_event_date:
                    continue
                raw_v = str(f.reviewed_value or f.original_value or "")
                if target == "Blood Pressure" and "/" in raw_v:
                    parts = raw_v.split("/")
                    try:
                        sys_v, dia_v = float(parts[0]), float(parts[1])
                        units_seen.add(f.original_unit or "mmHg")
                        pts.append({
                            "date": f.clinical_event_date.strftime("%Y-%m-%d"),
                            "value": sys_v,
                            "diastolic": dia_v,
                            "unit": f.original_unit or "mmHg",
                            "encounter_id": f.encounter_id,
                        })
                    except ValueError:
                        pass
                else:
                    m_num = re.search(r"-?\d+(?:\.\d+)?", raw_v)
                    if m_num:
                        u = (f.normalized_unit or f.original_unit or "").strip()
                        if u:
                            units_seen.add(u)
                        pts.append({
                            "date": f.clinical_event_date.strftime("%Y-%m-%d"),
                            "value": float(m_num.group(0)),
                            "unit": u,
                            "encounter_id": f.encounter_id,
                        })
            if pts:
                comparable = len(units_seen) <= 1
                trends[target] = {
                    "metric": target,
                    "unit": next(iter(units_seen)) if len(units_seen) == 1 else "mixed",
                    "comparable": comparable,
                    "non_comparable_reason": (
                        f"Measurements recorded in differing units ({', '.join(sorted(units_seen))}); direct trend line disabled."
                        if not comparable else None
                    ),
                    "points": pts,
                }

        return {
            "patient_mrn": patient.mrn,
            "mode": mode,
            "events": events,
            "trends": trends,
        }

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------
    def _serialize_patient(self, p: Patient) -> Dict[str, Any]:
        return {
            "id": p.id,
            "mrn": p.mrn,
            "name": p.name,
            "age": p.age,
            "gender": p.gender,
            "date_of_birth": p.date_of_birth.isoformat() if p.date_of_birth else None,
            "blood_group": p.blood_group,
            "preferred_language": p.preferred_language,
            "phone": p.phone,
            "email": p.email,
            "address": p.address,
            "emergency_contact_name": p.emergency_contact_name,
            "emergency_contact_phone": p.emergency_contact_phone,
            "emergency_contact_relationship": p.emergency_contact_relationship,
            "known_allergies": p.known_allergies or [],
            "past_medical_history_summary": p.past_medical_history_summary,
            "past_surgical_history_summary": p.past_surgical_history_summary,
            "risk_factors_summary": p.risk_factors_summary or [],
            "data_source": p.data_source or "SYNTHETIC",
            "external_source_id": p.external_source_id,
            "external_dataset_name": p.external_dataset_name,
            "organization_id": p.organization_id,
            "primary_physician_id": p.primary_physician_id,
            "created_at": p.created_at.isoformat(),
            "updated_at": p.updated_at.isoformat(),
        }

    def _serialize_encounter(self, e: Encounter) -> Dict[str, Any]:
        ipd = self.db.query(InpatientAdmission).filter_by(encounter_id=e.id).first()
        opd = self.db.query(OutpatientConsultation).filter_by(encounter_id=e.id).first()
        sums = sorted([s for s in e.discharge_summaries if not s.is_deleted], key=lambda s: s.version, reverse=True)
        return {
            "id": e.id,
            "patient_id": e.patient_id,
            "admission_date": e.admission_date.isoformat(),
            "discharge_date": e.discharge_date.isoformat() if e.discharge_date else None,
            "status": e.status,
            "clinical_status_code": e.clinical_status_code or e.status,
            "encounter_type": e.encounter_type,
            "encounter_mode": "IPD" if e.encounter_type == "inpatient" else "OPD",
            "referring_encounter_id": e.referring_encounter_id,
            "primary_diagnosis": e.primary_diagnosis,
            "reason_for_visit": e.reason_for_visit,
            "chief_complaint": e.chief_complaint,
            "admitting_doctor": e.admitting_doctor,
            "department": e.department,
            "data_source": e.data_source,
            "discharge_summary_id": sums[0].id if sums else None,
            "inpatient_details": {
                "admission_uid": ipd.admission_uid,
                "admission_type": ipd.admission_type,
                "ward": ipd.ward,
                "room": ipd.room,
                "bed": ipd.bed,
                "admission_status": ipd.admission_status,
                "discharge_condition": ipd.discharge_condition,
                "follow_up_date": ipd.follow_up_date.isoformat() if ipd.follow_up_date else None,
            } if ipd else None,
            "outpatient_details": {
                "consultation_uid": opd.consultation_uid,
                "visit_type": opd.visit_type,
                "visit_status": opd.visit_status,
                "follow_up_date": opd.follow_up_date.isoformat() if opd.follow_up_date else None,
                "clinical_assessment": opd.clinical_assessment,
                "treatment_advice": opd.treatment_advice,
            } if opd else None,
            "created_at": e.created_at.isoformat(),
            "updated_at": e.updated_at.isoformat(),
        }

    def _serialize_assignment(self, a: CareTeamAssignment) -> Dict[str, Any]:
        return {
            "id": a.id,
            "assignment_uid": a.assignment_uid,
            "encounter_id": a.encounter_id,
            "patient_id": a.patient_id,
            "professional_id": a.professional_id,
            "clinician_name": a.professional.display_name if a.professional else "",
            "professional_role": a.professional.professional_role if a.professional else "",
            "specialty": a.professional.specialty if a.professional else "",
            "role_in_encounter": a.role_in_encounter,
            "access_scope": a.access_scope,
            "review_responsibility": a.review_responsibility,
            "assigned_at": a.assigned_at.isoformat(),
            "status": a.status,
        }

    def _serialize_note(self, n: ClinicalNoteEntry) -> Dict[str, Any]:
        return {
            "id": n.id,
            "note_uid": n.note_uid,
            "patient_id": n.patient_id,
            "encounter_id": n.encounter_id,
            "author_name": n.author_name,
            "professional_role": n.professional_role,
            "department": n.department,
            "template_type": n.template_type,
            "master_category": n.master_category,
            "title": n.title,
            "content": n.content,
            "structured_sections": n.structured_sections,
            "event_datetime": n.event_datetime.isoformat(),
            "note_status": n.note_status,
            "version": n.version,
            "parent_note_id": n.parent_note_id,
            "amendment_reason": n.amendment_reason,
            "created_at": n.created_at.isoformat(),
        }
