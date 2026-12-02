"""Clinician auth, profile, dashboard counters & authorized patient directory."""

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


class DashboardServiceMixin:
    db: Session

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

