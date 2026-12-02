"""Longitudinal multi-mode timeline and unit-checked numeric trend series."""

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


class LongitudinalServiceMixin:
    db: Session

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

