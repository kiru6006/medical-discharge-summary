"""Patient 360 overview, 31-category aggregation, and scoped in-patient search."""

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


class Patient360ServiceMixin:
    db: Session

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

