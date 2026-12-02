"""Shared lookup & serialization helpers for ClinicalWorkspaceService."""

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


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class WorkspaceSerializersMixin:
    db: Session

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

