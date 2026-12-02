"""Scoped clinical summaries, Layer-4 physician review, safe bulk review & export."""

import os
import re
import uuid
from collections import defaultdict
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.models.db import Document, Encounter, Patient, SystemSetting
from app.services.hospital_detector import detect_hospital_source
from app.clinical_intelligence.constants import (
    MASTER_CATEGORIES,
    ProcessingStage,
    ProcessingStatus,
    HumanReviewStatus,
    ReviewDecision,
    EvidenceVerificationStatus,
)
from app.clinical_intelligence.models import (
    DocumentPage,
    EvidenceSpan,
    ClinicalFact,
    PhysicianReview,
    ProcessingJob,
    ClinicalReportSummary,
)
from app.clinical_intelligence.schemas import (
    ClinicalDocumentResponse,
    ClinicalFactResponse,
    DocumentPageResponse,
    EvidenceSpanResponse,
    ProcessingJobResponse,
    CategorySummaryTile,
    DailyRecordGroup,
    PhysicianReviewCreate,
    PhysicianReviewResponse,
    BulkReviewRequest,
    BulkReviewResponse,
    GenerateClinicalSummaryRequest,
    ClinicalReportSummaryResponse,
    ResolveQuarantineRequest,
    ExportReportResponse,
)
from app.clinical_intelligence.file_security import (
    validate_uploaded_file,
    detect_and_sanitize_prompt_injection,
    check_patient_identity_conflict,
)
from app.clinical_intelligence.parsers import parse_document
from app.clinical_intelligence.extractor import (
    classify_page,
    extract_facts_from_page,
    detect_duplicates_and_conflicts,
)

from app.clinical_intelligence.ingestion_service import _utcnow


class ReviewExportServiceMixin:
    db: Session

    def generate_clinical_summary(
        self,
        encounter_id: int,
        req: GenerateClinicalSummaryRequest,
    ) -> ClinicalReportSummaryResponse:
        encounter = self._get_encounter_or_404(encounter_id)
        q = self.db.query(ClinicalFact).filter(ClinicalFact.is_deleted == False)

        if req.summary_scope == "longitudinal":
            q = q.filter(ClinicalFact.patient_id == encounter.patient_id)
        else:
            q = q.filter(ClinicalFact.encounter_id == encounter_id)

        if req.summary_scope == "document" and req.document_id:
            q = q.filter(ClinicalFact.document_id == req.document_id)
        elif req.summary_scope == "category" and req.scope_key != "all":
            q = q.filter(ClinicalFact.master_category == req.scope_key.upper())

        facts = q.order_by(ClinicalFact.master_category.asc(), ClinicalFact.clinical_event_date.asc().nullslast()).all()
        if req.summary_scope == "daily" and req.scope_key != "all":
            facts = [f for f in facts if f.clinical_event_date and f.clinical_event_date.strftime("%Y-%m-%d") == req.scope_key]

        includes_unreviewed = any(f.human_review_status not in {"ACCEPTED", "CORRECTED"} for f in facts)
        conflicts_cnt = sum(1 for f in facts if f.is_conflicting)

        lines: List[str] = []
        if includes_unreviewed:
            lines.append("> **DRAFT NOTICE:** Includes unreviewed extracted clinical facts. Physician verification required.")
        if conflicts_cnt > 0:
            lines.append(f"> **CONFLICT ALERT:** {conflicts_cnt} unresolved conflicting measurement(s) preserved below — not silently omitted.")

        if not facts:
            lines.append("No documented clinical facts available for the selected scope. Missing information is not inferred.")
        else:
            by_cat: Dict[str, List[ClinicalFact]] = defaultdict(list)
            for f in facts:
                if f.human_review_status == HumanReviewStatus.REJECTED.value:
                    continue
                by_cat[f.reviewed_category or f.master_category].append(f)

            for code in sorted(by_cat.keys()):
                meta = MASTER_CATEGORIES.get(code, MASTER_CATEGORIES["W"])
                lines.append(f"\n### {code}. {meta['title']}")
                for f in by_cat[code]:
                    val_disp = f.reviewed_value or f.original_value or f.original_text
                    unit_disp = f" {f.original_unit}" if f.original_unit and f.original_unit not in str(val_disp) else ""
                    status_tag = f"[{f.clinical_event_status}]"
                    if f.negation_status == "NEGATED":
                        status_tag = "[NEGATED]"
                    review_tag = " [PHYSICIAN REVIEWED]" if f.human_review_status in {"ACCEPTED", "CORRECTED"} else " [UNREVIEWED]"
                    warn_tag = ""
                    if f.is_conflicting:
                        warn_tag += " [CONFLICTING RECORD]"
                    if f.extraction_status == "UNCERTAIN" or f.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS"}:
                        warn_tag += " [UNCERTAIN]"
                    date_tag = f" ({f.clinical_event_date.strftime('%Y-%m-%d')})" if f.clinical_event_date else ""
                    page_num = f.evidence_span.page_number if f.evidence_span else 1
                    lines.append(f"- **{f.fact_label}**: {val_disp}{unit_disp}{date_tag} {status_tag}{review_tag}{warn_tag} *(Source: Doc #{f.document_id}, p.{page_num})*")

        # Versioned insert (never overwrite verified summary!)
        prev_count = (
            self.db.query(ClinicalReportSummary)
            .filter(
                ClinicalReportSummary.encounter_id == encounter_id,
                ClinicalReportSummary.summary_scope == req.summary_scope,
                ClinicalReportSummary.scope_key == req.scope_key,
            )
            .count()
        )
        ev_refs = [
            {
                "fact_id": f.id,
                "document_id": f.document_id,
                "page_number": f.evidence_span.page_number if f.evidence_span else 1,
                "quote": f.original_text[:180],
            }
            for f in facts
        ]
        summary = ClinicalReportSummary(
            patient_id=encounter.patient_id,
            encounter_id=encounter.id,
            document_id=req.document_id,
            summary_scope=req.summary_scope,
            scope_key=req.scope_key,
            summary_text="\n".join(lines).strip(),
            source_fact_ids=[f.id for f in facts],
            evidence_refs=ev_refs,
            includes_unreviewed=includes_unreviewed,
            unresolved_contradictions_count=conflicts_cnt,
            summary_version=prev_count + 1,
            verification_status="PENDING",
            review_status=HumanReviewStatus.PENDING_REVIEW.value,
        )
        self.db.add(summary)
        self.db.commit()
        self.db.refresh(summary)
        return ClinicalReportSummaryResponse.model_validate(summary)

    def list_clinical_summaries(self, encounter_id: int) -> List[ClinicalReportSummaryResponse]:
        self._get_encounter_or_404(encounter_id)
        rows = (
            self.db.query(ClinicalReportSummary)
            .filter(ClinicalReportSummary.encounter_id == encounter_id, ClinicalReportSummary.is_deleted == False)
            .order_by(ClinicalReportSummary.created_at.desc())
            .all()
        )
        return [ClinicalReportSummaryResponse.model_validate(r) for r in rows]

    def submit_physician_review(self, req: PhysicianReviewCreate) -> PhysicianReviewResponse:
        encounter = self._get_encounter_or_404(req.encounter_id)

        # Require mandatory correction reason for clinically important corrections
        if req.decision == ReviewDecision.CORRECT.value and not (req.correction_reason and req.correction_reason.strip()):
            raise HTTPException(status_code=400, detail="A correction_reason is mandatory when correcting clinical facts or claims.")

        original_snapshot: Dict[str, Any] = {}
        ev_span_id: Optional[int] = None

        if req.target_type == "fact":
            fact = self.db.query(ClinicalFact).filter(ClinicalFact.id == req.target_id, ClinicalFact.is_deleted == False).first()
            if not fact:
                raise HTTPException(status_code=404, detail=f"ClinicalFact {req.target_id} not found")
            ev_span_id = fact.evidence_span_id
            original_snapshot = {
                "original_text": fact.original_text,
                "original_value": fact.original_value,
                "original_unit": fact.original_unit,
                "master_category": fact.master_category,
                "human_review_status": fact.human_review_status,
            }
            # Layer 4 overlay: NEVER overwrite original_text / original_value!
            decision_map = {
                ReviewDecision.ACCEPT.value: HumanReviewStatus.ACCEPTED.value,
                ReviewDecision.CORRECT.value: HumanReviewStatus.CORRECTED.value,
                ReviewDecision.REJECT.value: HumanReviewStatus.REJECTED.value,
                ReviewDecision.MARK_UNCERTAIN.value: HumanReviewStatus.CLARIFICATION_REQUIRED.value,
                ReviewDecision.NOT_APPLICABLE.value: HumanReviewStatus.REJECTED.value,
                ReviewDecision.REQUEST_CLARIFICATION.value: HumanReviewStatus.CLARIFICATION_REQUIRED.value,
                ReviewDecision.ASSIGN_SPECIALIST.value: HumanReviewStatus.UNDER_REVIEW.value,
                ReviewDecision.ESCALATE.value: HumanReviewStatus.UNDER_REVIEW.value,
            }
            fact.human_review_status = decision_map.get(req.decision, HumanReviewStatus.UNDER_REVIEW.value)
            if req.decision == ReviewDecision.CORRECT.value and req.reviewed_value:
                if "value" in req.reviewed_value:
                    fact.reviewed_value = str(req.reviewed_value["value"])
                if "category" in req.reviewed_value:
                    fact.reviewed_category = str(req.reviewed_value["category"]).upper()
            if req.assigned_to_role:
                fact.assigned_reviewer_role = req.assigned_to_role
            if req.decision == ReviewDecision.ACCEPT.value:
                fact.verification_status = EvidenceVerificationStatus.SUPPORTED.value

        elif req.target_type == "summary":
            summ = self.db.query(ClinicalReportSummary).filter(ClinicalReportSummary.id == req.target_id).first()
            if not summ:
                raise HTTPException(status_code=404, detail=f"ClinicalReportSummary {req.target_id} not found")
            original_snapshot = {"review_status": summ.review_status, "summary_version": summ.summary_version}
            if req.decision == ReviewDecision.ACCEPT.value:
                summ.review_status = HumanReviewStatus.ACCEPTED.value
            elif req.decision == ReviewDecision.REJECT.value:
                summ.review_status = HumanReviewStatus.REJECTED.value
            else:
                summ.review_status = HumanReviewStatus.UNDER_REVIEW.value

        prev_reviews = (
            self.db.query(PhysicianReview)
            .filter(PhysicianReview.target_type == req.target_type, PhysicianReview.target_id == req.target_id)
            .count()
        )
        review = PhysicianReview(
            review_uid=f"REV-{uuid.uuid4().hex[:10]}",
            patient_id=encounter.patient_id,
            encounter_id=encounter.id,
            target_type=req.target_type,
            target_id=req.target_id,
            reviewer_id=req.reviewer_id,
            reviewer_name=req.reviewer_name,
            reviewer_role=req.reviewer_role,
            original_value=original_snapshot,
            reviewed_value=req.reviewed_value,
            decision=req.decision,
            correction_reason=req.correction_reason,
            assigned_to_role=req.assigned_to_role,
            evidence_span_id=ev_span_id,
            review_version=prev_reviews + 1,
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)

        self.audit.log(
            actor=req.reviewer_name,
            action="physician_review",
            entity_type=req.target_type,
            entity_id=req.target_id,
            description=f"{req.decision} by {req.reviewer_name} ({req.reviewer_role})",
            before_state=original_snapshot,
            after_state={"decision": req.decision, "reviewed_value": req.reviewed_value, "reason": req.correction_reason},
        )
        return PhysicianReviewResponse.model_validate(review)

    def bulk_review_facts(self, req: BulkReviewRequest) -> BulkReviewResponse:
        """Section 20: Bulk review must NEVER silently approve unresolved high-risk / conflicting / uncertain findings."""
        self._get_encounter_or_404(req.encounter_id)
        accepted: List[int] = []
        blocked: List[int] = []

        for fid in req.fact_ids:
            fact = self.db.query(ClinicalFact).filter(ClinicalFact.id == fid, ClinicalFact.encounter_id == req.encounter_id, ClinicalFact.is_deleted == False).first()
            if not fact:
                continue
            is_high_risk = (
                fact.is_conflicting
                or fact.extraction_status == "UNCERTAIN"
                or fact.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS"}
                or fact.human_review_status in {"CLARIFICATION_REQUIRED", "RE_REVIEW_REQUIRED"}
                or fact.verification_status in {"CONTRADICTED", "UNSUPPORTED", "TEMPORALLY_INCONSISTENT"}
            )
            if req.decision == ReviewDecision.ACCEPT.value and is_high_risk:
                blocked.append(fid)
                continue
            self.submit_physician_review(PhysicianReviewCreate(
                encounter_id=req.encounter_id,
                target_type="fact",
                target_id=fid,
                reviewer_id=req.reviewer_id,
                reviewer_name=req.reviewer_name,
                reviewer_role=req.reviewer_role,
                decision=req.decision,
                correction_reason=req.correction_reason,
            ))
            accepted.append(fid)

        msg = f"Bulk review processed {len(accepted)} fact(s)."
        if blocked:
            msg += f" Blocked {len(blocked)} high-risk/conflicting/uncertain fact(s) requiring individual physician review."
        return BulkReviewResponse(accepted_ids=accepted, blocked_high_risk_ids=blocked, message=msg)

    def list_reviews(self, encounter_id: int) -> List[PhysicianReviewResponse]:
        self._get_encounter_or_404(encounter_id)
        rows = (
            self.db.query(PhysicianReview)
            .filter(PhysicianReview.encounter_id == encounter_id, PhysicianReview.is_deleted == False)
            .order_by(PhysicianReview.created_at.desc())
            .all()
        )
        return [PhysicianReviewResponse.model_validate(r) for r in rows]

    def export_report(self, encounter_id: int, report_type: str = "complete_encounter") -> ExportReportResponse:
        encounter = self._get_encounter_or_404(encounter_id)
        patient = encounter.patient
        docs = self.list_encounter_documents(encounter_id)
        facts = self.list_clinical_facts(encounter_id)
        reviews = self.list_reviews(encounter_id)

        unresolved: List[str] = []
        for f in facts:
            if f.is_conflicting and f.human_review_status not in {"ACCEPTED", "CORRECTED"}:
                unresolved.append(f"Unresolved conflict on {f.fact_label} (Fact #{f.id})")
            if f.extraction_status == "UNCERTAIN" and f.human_review_status not in {"ACCEPTED", "CORRECTED"}:
                unresolved.append(f"Uncertain extraction on {f.fact_label} (Fact #{f.id})")
            if f.human_review_status == HumanReviewStatus.RE_REVIEW_REQUIRED.value:
                unresolved.append(f"Re-review required on {f.fact_label} (Fact #{f.id})")

        unreviewed_count = sum(1 for f in facts if f.human_review_status not in {"ACCEPTED", "CORRECTED", "REJECTED"})
        is_draft = unreviewed_count > 0 or len(unresolved) > 0 or len(facts) == 0
        review_status = "DRAFT_UNREVIEWED" if is_draft else "PHYSICIAN_REVIEWED"
        draft_warning = (
            f"DRAFT — {unreviewed_count} unreviewed fact(s), {len(unresolved)} unresolved issue(s). Not an approved clinical report."
            if is_draft
            else None
        )

        # Build markdown body
        header = [
            f"# Clinical Report — {report_type.replace('_', ' ').title()}",
            f"- **Patient:** {patient.name if patient else 'Unknown'} (`{patient.mrn if patient else 'N/A'}`)",
            f"- **Encounter ID:** {encounter.id} | **Admission:** {encounter.admission_date}",
            f"- **Review Status:** `{review_status}`",
        ]
        if draft_warning:
            header.append(f"\n> **WARNING:** {draft_warning}\n")

        if report_type == "discrepancy":
            header.append("## Discrepancies & Unresolved Findings")
            for issue in unresolved or ["No unresolved discrepancies detected."]:
                header.append(f"- {issue}")
        elif report_type == "original_extracted_text":
            header.append("## Original Extracted Document Text")
            for d in docs:
                db_doc = self._get_document_or_404(d.id)
                header.append(f"\n### Document #{d.id}: {d.file_name} ({d.processing_status})\n```text\n{(db_doc.raw_text or '')[:3000]}\n```")
        else:
            sum_resp = self.generate_clinical_summary(
                encounter_id,
                GenerateClinicalSummaryRequest(summary_scope="encounter", scope_key="all"),
            )
            header.append(sum_resp.summary_text)

        return ExportReportResponse(
            report_type=report_type,
            report_version=1,
            generated_at=_utcnow(),
            patient_mrn=patient.mrn if patient else "UNKNOWN",
            patient_name=patient.name if patient else "Unknown",
            encounter_id=encounter.id,
            review_status=review_status,
            is_draft=is_draft,
            draft_warning=draft_warning,
            unresolved_issues=unresolved,
            source_documents=[{"id": d.id, "file_name": d.file_name, "checksum": d.checksum_sha256, "role": d.professional_role} for d in docs],
            reviewer_details=[{"reviewer_name": r.reviewer_name, "reviewer_role": r.reviewer_role, "decision": r.decision, "timestamp": r.created_at.isoformat()} for r in reviews[:20]],
            content_markdown="\n".join(header),
        )

