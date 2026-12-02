"""Manual clinical note authoring and immutable versioned amendments."""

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

from app.clinical_workspace.serializers import _utcnow


class NotesServiceMixin:
    db: Session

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

