"""
Clinical Document Intelligence Service — Orchestrates Stages 1-12:
- Stage 1: File validation, SHA-256 checksum, duplicate detection, patient mismatch quarantine
- Stage 2-6: Multiformat parsing, page-level classification, text/OCR/table/chart extraction
- Stage 7-9: Clinical entity extraction, normalization, A-W categorization, duplicate/conflict detection
- Stage 10: Multi-scope versioned summary generation (document, category, daily, encounter, longitudinal, discharge_draft)
- Stage 11: Independent evidence verification integration
- Stage 12: Non-destructive Layer-4 physician review, specialist assignment, escalation, re-review trigger & export
"""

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
from app.services.audit_service import AuditService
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


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ClinicalIntelligenceService:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)

    def _get_encounter_or_404(self, encounter_id: int) -> Encounter:
        enc = self.db.query(Encounter).filter(Encounter.id == encounter_id, Encounter.is_deleted == False).first()
        if not enc:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")
        return enc

    def _get_document_or_404(self, doc_id: int) -> Document:
        doc = self.db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        return doc

    def _record_job(
        self,
        doc_id: int,
        stage: str,
        status: str,
        error_details: Optional[str] = None,
        metrics: Optional[Dict[str, Any]] = None,
        increment_retry: bool = False,
    ) -> ProcessingJob:
        existing = (
            self.db.query(ProcessingJob)
            .filter(ProcessingJob.document_id == doc_id, ProcessingJob.stage == stage, ProcessingJob.is_deleted == False)
            .first()
        )
        now = _utcnow()
        if existing:
            existing.status = status
            existing.error_details = error_details
            existing.metrics_json = metrics or existing.metrics_json
            if increment_retry:
                existing.retry_count += 1
            existing.completed_at = now if status in {"COMPLETED", "PARTIAL", "FAILED", "SKIPPED"} else None
            self.db.flush()
            return existing

        job = ProcessingJob(
            job_uid=f"JOB-{uuid.uuid4().hex[:10]}",
            document_id=doc_id,
            stage=stage,
            status=status,
            retry_count=0,
            error_details=error_details,
            metrics_json=metrics,
            started_at=now,
            completed_at=now if status in {"COMPLETED", "PARTIAL", "FAILED", "SKIPPED"} else None,
        )
        self.db.add(job)
        self.db.flush()
        return job

    def _to_doc_response(self, doc: Document, is_duplicate: bool = False) -> ClinicalDocumentResponse:
        jobs = (
            self.db.query(ProcessingJob)
            .filter(ProcessingJob.document_id == doc.id, ProcessingJob.is_deleted == False)
            .order_by(ProcessingJob.id.asc())
            .all()
        )
        facts_count = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.document_id == doc.id, ClinicalFact.is_deleted == False)
            .count()
        )
        return ClinicalDocumentResponse(
            id=doc.id,
            encounter_id=doc.encounter_id,
            file_name=doc.file_name,
            file_path=doc.file_path,
            file_type=doc.file_type,
            file_size_bytes=doc.file_size_bytes,
            page_count=doc.page_count,
            document_type=doc.document_type,
            checksum_sha256=doc.checksum_sha256,
            clinical_department=doc.clinical_department,
            author_name=doc.author_name,
            professional_role=doc.professional_role,
            document_date=doc.document_date,
            clinical_event_date=doc.clinical_event_date,
            uploading_user=doc.uploading_user,
            processing_status=doc.processing_status or ProcessingStatus.UPLOADED.value,
            review_status=doc.review_status or HumanReviewStatus.NOT_REVIEWED.value,
            extraction_status=doc.extraction_status,
            extraction_error=doc.extraction_error,
            quarantine_reason=doc.quarantine_reason,
            has_handwriting=bool(doc.has_handwriting),
            has_tables=bool(doc.has_tables),
            has_charts=bool(doc.has_charts),
            security_flags=doc.security_flags or [],
            source_hospital_name=doc.source_hospital_name or doc.source_hospital,
            is_external=bool(doc.is_external),
            is_duplicate_upload=is_duplicate,
            facts_count=facts_count,
            created_at=doc.created_at,
            jobs=[ProcessingJobResponse.model_validate(j) for j in jobs],
        )

    def _to_fact_response(self, fact: ClinicalFact) -> ClinicalFactResponse:
        cat_info = MASTER_CATEGORIES.get(fact.master_category, MASTER_CATEGORIES["W"])
        doc = self.db.query(Document).filter(Document.id == fact.document_id).first()
        span_resp = EvidenceSpanResponse.model_validate(fact.evidence_span) if fact.evidence_span else None
        return ClinicalFactResponse(
            id=fact.id,
            fact_uid=fact.fact_uid,
            patient_id=fact.patient_id,
            encounter_id=fact.encounter_id,
            document_id=fact.document_id,
            evidence_span_id=fact.evidence_span_id,
            master_category=fact.master_category,
            master_category_title=cat_info["title"],
            fact_type=fact.fact_type,
            fact_label=fact.fact_label,
            original_text=fact.original_text,
            original_value=fact.original_value,
            original_unit=fact.original_unit,
            normalized_value=fact.normalized_value,
            normalized_unit=fact.normalized_unit,
            normalized_term=fact.normalized_term,
            conversion_method=fact.conversion_method,
            structured_payload=fact.structured_payload,
            extraction_status=fact.extraction_status,
            clinical_event_status=fact.clinical_event_status,
            negation_status=fact.negation_status,
            uncertainty_status=fact.uncertainty_status,
            verification_status=fact.verification_status,
            human_review_status=fact.human_review_status,
            clinical_event_date=fact.clinical_event_date,
            documentation_date=fact.documentation_date,
            source_author=fact.source_author,
            professional_role=fact.professional_role,
            department=fact.department,
            extraction_confidence=fact.extraction_confidence,
            extraction_version=fact.extraction_version,
            parser_version=fact.parser_version,
            duplicate_group_id=fact.duplicate_group_id,
            is_duplicate_mention=fact.is_duplicate_mention,
            conflict_group_id=fact.conflict_group_id,
            is_conflicting=fact.is_conflicting,
            conflict_details=fact.conflict_details,
            assigned_reviewer_role=fact.assigned_reviewer_role,
            assigned_reviewer_name=fact.assigned_reviewer_name,
            error_origins=fact.error_origins or [],
            reviewed_value=fact.reviewed_value,
            reviewed_category=fact.reviewed_category,
            evidence_span=span_resp,
            document_name=doc.file_name if doc else None,
            created_at=fact.created_at,
        )

    # ------------------------------------------------------------------
    # Stage 1-9: Upload & Process Clinical Document
    # ------------------------------------------------------------------
    def upload_and_process(
        self,
        encounter_id: int,
        file: UploadFile,
        document_type: Optional[str] = None,
        clinical_department: Optional[str] = None,
        author_name: Optional[str] = None,
        professional_role: Optional[str] = None,
        document_date: Optional[date] = None,
        clinical_event_date: Optional[date] = None,
        uploading_user: str = "Dr. K. S. Sharma",
        auto_process: bool = True,
    ) -> ClinicalDocumentResponse:
        encounter = self._get_encounter_or_404(encounter_id)
        patient = encounter.patient
        mrn = patient.mrn if patient else "UNKNOWN"
        filename = os.path.basename(file.filename or f"clinical_doc_{uuid.uuid4().hex[:6]}")
        content = file.file.read()

        # Stage 1: File Validation & Security
        val = validate_uploaded_file(filename, content, file.content_type)

        # Reject active executables/macros completely; preserve unsupported/corrupted uploads for transparency
        if not val.is_valid and any(f in val.security_flags for f in ["BLOCKED_FORMAT", "EXECUTABLE_SIGNATURE", "MACRO_BLOCKED", "ZIP_BOMB_GUARD", "SIZE_EXCEEDED"]):
            raise HTTPException(status_code=400, detail=val.error_message)

        # Duplicate checksum check within encounter
        dup_doc = (
            self.db.query(Document)
            .filter(
                Document.encounter_id == encounter_id,
                Document.checksum_sha256 == val.checksum_sha256,
                Document.is_deleted == False,
            )
            .first()
        )
        if dup_doc:
            return self._to_doc_response(dup_doc, is_duplicate=True)

        # Preserve immutable original file on disk
        storage_dir = Path(settings.DOCUMENTS_STORAGE_PATH) / mrn / str(encounter_id)
        storage_dir.mkdir(parents=True, exist_ok=True)
        unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
        file_path = storage_dir / unique_name
        file_path.write_bytes(content)

        doc = Document(
            encounter_id=encounter_id,
            file_name=filename,
            file_path=str(file_path.relative_to(settings.ROOT_DIR)),
            file_type=val.file_type,
            file_size_bytes=len(content),
            document_type=document_type,
            checksum_sha256=val.checksum_sha256,
            clinical_department=clinical_department,
            author_name=author_name,
            professional_role=professional_role,
            document_date=document_date,
            clinical_event_date=clinical_event_date or document_date,
            uploading_user=uploading_user,
            processing_status=ProcessingStatus.VALIDATING.value if val.is_valid else ProcessingStatus.FAILED.value,
            review_status=HumanReviewStatus.NOT_REVIEWED.value,
            extraction_status="pending" if val.is_valid else "failed",
            extraction_error=val.error_message,
            security_flags=val.security_flags,
        )
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)

        self._record_job(
            doc.id,
            ProcessingStage.VALIDATE.value,
            "COMPLETED" if val.is_valid else "FAILED",
            error_details=val.error_message,
            metrics={"checksum": val.checksum_sha256, "size_bytes": len(content), "security_flags": val.security_flags},
        )
        self.db.commit()

        self.audit.log(
            actor=uploading_user,
            action="upload",
            entity_type="document",
            entity_id=doc.id,
            description=f"Clinical Intelligence upload: {filename} ({val.file_type})",
            after_state={"checksum": val.checksum_sha256, "status": doc.processing_status, "role": professional_role},
        )

        if not val.is_valid:
            return self._to_doc_response(doc)

        if auto_process:
            return self.process_document(doc.id, actor=uploading_user)
        return self._to_doc_response(doc)

    def process_document(
        self,
        doc_id: int,
        actor: str = "SYSTEM",
        bypass_quarantine: bool = False,
        only_stage: Optional[str] = None,
    ) -> ClinicalDocumentResponse:
        doc = self._get_document_or_404(doc_id)
        encounter = self._get_encounter_or_404(doc.encounter_id)
        patient = encounter.patient

        full_path = settings.ROOT_DIR / doc.file_path
        if not full_path.exists():
            doc.processing_status = ProcessingStatus.FAILED.value
            doc.extraction_status = "failed"
            doc.extraction_error = "Original source file missing on disk."
            self._record_job(doc.id, ProcessingStage.EXTRACT_TEXT.value, "FAILED", error_details=doc.extraction_error)
            self.db.commit()
            return self._to_doc_response(doc)

        processed_dir = full_path.parent / "_processed"

        # Stage 2-6: Parsing (Text, OCR, Tables, Charts)
        doc.processing_status = ProcessingStatus.EXTRACTING.value
        self.db.flush()

        parse_res = parse_document(full_path, doc.file_type, processed_dir=processed_dir)
        if parse_res.error:
            doc.processing_status = ProcessingStatus.FAILED.value
            doc.extraction_status = "failed"
            doc.extraction_error = parse_res.error
            self._record_job(doc.id, ProcessingStage.EXTRACT_TEXT.value, "FAILED", error_details=parse_res.error, increment_retry=bool(only_stage))
            self.db.commit()
            return self._to_doc_response(doc)

        self._record_job(doc.id, ProcessingStage.PREPROCESS.value, "COMPLETED", metrics={"pages": len(parse_res.pages)})
        self._record_job(doc.id, ProcessingStage.EXTRACT_TEXT.value, parse_res.text_stage_status, metrics={"parser": parse_res.parser_used}, increment_retry=only_stage == ProcessingStage.EXTRACT_TEXT.value)
        self._record_job(doc.id, ProcessingStage.EXTRACT_TABLES.value, parse_res.table_stage_status, metrics={"tables_count": sum(len(p.tables) for p in parse_res.pages)}, increment_retry=only_stage == ProcessingStage.EXTRACT_TABLES.value)
        self._record_job(doc.id, ProcessingStage.EXTRACT_CHARTS.value, parse_res.chart_stage_status, metrics={"charts_count": sum(len(p.charts) for p in parse_res.pages)}, increment_retry=only_stage == ProcessingStage.EXTRACT_CHARTS.value)

        # Combine raw text & run security prompt-injection sanitization + patient identity check
        raw_texts: List[str] = []
        all_sec_flags = list(doc.security_flags or [])
        for p in parse_res.pages:
            raw_page_txt = p.native_text or p.ocr_text or ""
            sanitized, inj_flags = detect_and_sanitize_prompt_injection(raw_page_txt)
            for fl in inj_flags:
                if fl not in all_sec_flags:
                    all_sec_flags.append(fl)
            if p.native_text:
                p.native_text = sanitized
            elif p.ocr_text:
                p.ocr_text = sanitized
            raw_texts.append(sanitized)

        combined_text = "\n\n".join(raw_texts).strip()
        doc.security_flags = all_sec_flags
        doc.raw_text = combined_text
        doc.extracted_char_count = len(combined_text)
        doc.page_count = len(parse_res.pages)
        doc.extraction_method = parse_res.parser_used
        doc.has_handwriting = any(p.has_handwriting for p in parse_res.pages)
        doc.has_tables = any(p.has_tables for p in parse_res.pages)
        doc.has_charts = any(p.has_charts for p in parse_res.pages)
        doc.structured_tables = [t for p in parse_res.pages for t in p.tables]

        # Scenario 10: Patient identity conflict quarantine gate
        if not bypass_quarantine and patient is not None:
            conflict_reason = check_patient_identity_conflict(combined_text, patient.mrn, patient.name)
            if conflict_reason:
                doc.processing_status = ProcessingStatus.QUARANTINED.value
                doc.quarantine_reason = conflict_reason
                doc.extraction_status = "pending"
                self._record_job(doc.id, ProcessingStage.CLASSIFY.value, "SKIPPED", error_details=conflict_reason)
                self.db.commit()
                self.audit.log(
                    actor=actor,
                    action="quarantine",
                    entity_type="document",
                    entity_id=doc.id,
                    description=conflict_reason,
                )
                return self._to_doc_response(doc)

        # Detect hospital source if not explicitly provided
        if combined_text and not doc.source_hospital_name:
            name_s = self.db.query(SystemSetting).filter_by(key="home_hospital_name").first()
            city_s = self.db.query(SystemSetting).filter_by(key="home_hospital_city").first()
            home_name = name_s.value if name_s else "Apollo Hospitals"
            home_city = city_s.value if city_s else "Chennai"
            h_res = detect_hospital_source(combined_text, home_name, home_city)
            if h_res.get("hospital_name"):
                doc.source_hospital_name = h_res["hospital_name"]
                doc.source_hospital_city = h_res.get("city")
                doc.source_hospital_type = h_res.get("hospital_type")
                doc.is_external = bool(h_res.get("is_external", False))
                doc.hospital_detection_method = h_res.get("method")
                doc.hospital_detection_confidence = h_res.get("confidence", 0.9)

        # Idempotency guard: soft-delete prior unreviewed pages/facts for this document on re-process
        # (never deletes physician reviews!)
        self.db.query(ClinicalFact).filter(
            ClinicalFact.document_id == doc.id,
            ClinicalFact.human_review_status.in_(["NOT_REVIEWED", "PENDING_REVIEW"]),
        ).delete(synchronize_session=False)
        self.db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).delete(synchronize_session=False)
        self.db.flush()

        # Stage 3 + Stage 7-9: Page-level classification, entity extraction, normalization & categorization
        doc.processing_status = ProcessingStatus.CLASSIFYING.value
        page_categories: List[str] = []
        created_facts: List[ClinicalFact] = []

        for p in parse_res.pages:
            page_text = p.native_text or p.ocr_text or ""
            p_cat, p_dept, p_role, p_date = classify_page(page_text, p.tables)
            page_categories.append(p_cat)

            db_page = DocumentPage(
                document_id=doc.id,
                page_number=p.page_number,
                page_category=p_cat,
                clinical_department=doc.clinical_department or p_dept,
                professional_role=doc.professional_role or p_role,
                document_date=doc.document_date or p_date,
                original_image_path=p.original_image_path,
                processed_image_path=p.processed_image_path,
                native_text=p.native_text,
                ocr_text=p.ocr_text,
                ocr_confidence=p.ocr_confidence,
                has_text=p.has_text,
                has_tables=p.has_tables,
                has_handwriting=p.has_handwriting,
                has_images=p.has_images,
                has_charts=p.has_charts,
                tables_json=p.tables,
                charts_json=p.charts,
                extraction_status=p.extraction_status,
            )
            self.db.add(db_page)
            self.db.flush()

            drafts = extract_facts_from_page(
                text=page_text,
                page_number=p.page_number,
                page_category=p_cat,
                tables=p.tables,
                charts=p.charts,
                default_event_date=doc.clinical_event_date or doc.document_date or p_date or encounter.admission_date,
                is_ocr=bool(p.ocr_text and not p.native_text),
                has_handwriting=p.has_handwriting,
            )

            for d in drafts:
                span = EvidenceSpan(
                    evidence_uid=f"EVS-{uuid.uuid4().hex[:10]}",
                    document_id=doc.id,
                    page_id=db_page.id,
                    page_number=d.page_number,
                    original_text=d.original_text,
                    char_start=d.char_start,
                    char_end=d.char_end,
                    table_row=d.table_row,
                    table_col=d.table_col,
                    evidence_type=d.evidence_type,
                    clinical_event_date=d.clinical_event_date,
                )
                self.db.add(span)
                self.db.flush()

                cat_meta = MASTER_CATEGORIES.get(d.master_category, MASTER_CATEGORIES["W"])
                needs_clarif = d.extraction_status == "UNCERTAIN" or d.uncertainty_status == "AMBIGUOUS"
                review_st = HumanReviewStatus.CLARIFICATION_REQUIRED.value if needs_clarif else HumanReviewStatus.PENDING_REVIEW.value

                fact = ClinicalFact(
                    fact_uid=f"FACT-{uuid.uuid4().hex[:10]}",
                    patient_id=encounter.patient_id,
                    encounter_id=encounter.id,
                    document_id=doc.id,
                    evidence_span_id=span.id,
                    master_category=d.master_category,
                    fact_type=d.fact_type,
                    fact_label=d.fact_label,
                    original_text=d.original_text,
                    original_value=d.original_value,
                    original_unit=d.original_unit,
                    normalized_value=d.normalized_value,
                    normalized_unit=d.normalized_unit,
                    normalized_term=d.normalized_term,
                    conversion_method=d.conversion_method,
                    structured_payload=d.structured_payload,
                    extraction_status=d.extraction_status,
                    clinical_event_status=d.clinical_event_status,
                    negation_status=d.negation_status,
                    uncertainty_status=d.uncertainty_status,
                    verification_status=EvidenceVerificationStatus.SUPPORTED.value if d.confidence >= 0.80 else EvidenceVerificationStatus.UNVERIFIABLE.value,
                    human_review_status=review_st,
                    clinical_event_date=d.clinical_event_date,
                    documentation_date=datetime.combine(doc.document_date, datetime.min.time()) if doc.document_date else _utcnow(),
                    source_author=doc.author_name,
                    professional_role=doc.professional_role or db_page.professional_role,
                    department=doc.clinical_department or db_page.clinical_department,
                    extraction_confidence=d.confidence,
                    parser_version=parse_res.parser_used,
                    assigned_reviewer_role=cat_meta["primary_reviewer"],
                )
                self.db.add(fact)
                self.db.flush()
                created_facts.append(fact)

        if not doc.document_type and page_categories:
            unique_cats = [c for c in dict.fromkeys(page_categories) if c != "unclassified"]
            doc.document_type = "mixed_clinical_pdf" if len(unique_cats) > 1 else (unique_cats[0] if unique_cats else "other")

        self._record_job(doc.id, ProcessingStage.CLASSIFY.value, "COMPLETED", metrics={"page_categories": page_categories})
        self._record_job(doc.id, ProcessingStage.EXTRACT_ENTITIES.value, "COMPLETED", metrics={"facts_extracted": len(created_facts)})
        self._record_job(doc.id, ProcessingStage.NORMALIZE.value, "COMPLETED")
        self._record_job(doc.id, ProcessingStage.CATEGORIZE.value, "COMPLETED")

        # Duplicate & Conflict Detection against existing encounter facts (Scenarios 5, 6, 12)
        existing_enc_facts = (
            self.db.query(ClinicalFact)
            .filter(
                ClinicalFact.encounter_id == encounter.id,
                ClinicalFact.document_id != doc.id,
                ClinicalFact.is_deleted == False,
            )
            .all()
        )
        conflicts = detect_duplicates_and_conflicts(existing_enc_facts, created_facts)

        # Scenario 12: New conflicting document after prior physician review triggers RE_REVIEW_REQUIRED!
        affected_categories = {f.master_category for f in created_facts}
        if conflicts or affected_categories:
            for ef in existing_enc_facts:
                if ef.is_conflicting and ef.human_review_status in {"ACCEPTED", "CORRECTED"}:
                    ef.human_review_status = HumanReviewStatus.RE_REVIEW_REQUIRED.value
            # Mark previously reviewed summaries for affected categories/encounter as RE_REVIEW_REQUIRED
            prev_summaries = (
                self.db.query(ClinicalReportSummary)
                .filter(
                    ClinicalReportSummary.encounter_id == encounter.id,
                    ClinicalReportSummary.review_status.in_(["ACCEPTED", "REVIEW_COMPLETED", "APPROVED"]),
                    ClinicalReportSummary.is_deleted == False,
                )
                .all()
            )
            for ps in prev_summaries:
                if ps.summary_scope in {"encounter", "discharge_draft"} or ps.scope_key in affected_categories:
                    ps.review_status = HumanReviewStatus.RE_REVIEW_REQUIRED.value
                    ps.unresolved_contradictions_count += len(conflicts)

        # Finalize processing lifecycle state honestly (partial if any stage partial/failed)
        any_partial = any(s in {"PARTIAL", "FAILED"} for s in [parse_res.text_stage_status, parse_res.table_stage_status])
        doc.processing_status = ProcessingStatus.PARTIALLY_PROCESSED.value if any_partial else ProcessingStatus.READY_FOR_REVIEW.value
        doc.extraction_status = "completed" if combined_text or created_facts else "low_quality"
        doc.review_status = HumanReviewStatus.PENDING_REVIEW.value

        self._record_job(doc.id, ProcessingStage.VERIFY.value, "COMPLETED", metrics={"conflicts_detected": len(conflicts)})
        self.db.commit()
        self.db.refresh(doc)
        return self._to_doc_response(doc)

    def resolve_quarantine(self, doc_id: int, req: ResolveQuarantineRequest) -> ClinicalDocumentResponse:
        doc = self._get_document_or_404(doc_id)
        if doc.processing_status != ProcessingStatus.QUARANTINED.value:
            raise HTTPException(status_code=400, detail="Document is not in QUARANTINED status.")

        if req.action == "REJECT_DELETE":
            doc.is_deleted = True
            doc.quarantine_reason = f"Rejected by {req.reviewer_name}: {req.reason}"
            self.db.commit()
            self.audit.log(actor=req.reviewer_name, action="reject_quarantine", entity_type="document", entity_id=doc.id, description=req.reason)
            return self._to_doc_response(doc)

        if req.action == "CONFIRM_ASSIGN":
            doc.quarantine_reason = f"Manually confirmed by {req.reviewer_name}: {req.reason}"
            self.db.commit()
            self.audit.log(actor=req.reviewer_name, action="confirm_quarantine", entity_type="document", entity_id=doc.id, description=req.reason)
            return self.process_document(doc.id, actor=req.reviewer_name, bypass_quarantine=True)

        raise HTTPException(status_code=400, detail=f"Invalid action '{req.action}'. Use CONFIRM_ASSIGN or REJECT_DELETE.")

    def retry_stage(self, doc_id: int, stage: str) -> ClinicalDocumentResponse:
        doc = self._get_document_or_404(doc_id)
        return self.process_document(doc.id, actor="RETRY_WORKER", only_stage=stage)

    # ------------------------------------------------------------------
    # Retrieval: Documents, Pages, Facts, Categories (A-W), Daily Records
    # ------------------------------------------------------------------
    def list_encounter_documents(self, encounter_id: int) -> List[ClinicalDocumentResponse]:
        self._get_encounter_or_404(encounter_id)
        docs = (
            self.db.query(Document)
            .filter(Document.encounter_id == encounter_id, Document.is_deleted == False)
            .order_by(Document.created_at.desc())
            .all()
        )
        return [self._to_doc_response(d) for d in docs]

    def get_document_pages(self, doc_id: int) -> List[DocumentPageResponse]:
        self._get_document_or_404(doc_id)
        pages = (
            self.db.query(DocumentPage)
            .filter(DocumentPage.document_id == doc_id, DocumentPage.is_deleted == False)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )
        return [DocumentPageResponse.model_validate(p) for p in pages]

    def list_clinical_facts(
        self,
        encounter_id: int,
        category: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        review_status: Optional[str] = None,
        event_status: Optional[str] = None,
        only_conflicts: bool = False,
        only_uncertain: bool = False,
        document_id: Optional[int] = None,
    ) -> List[ClinicalFactResponse]:
        self._get_encounter_or_404(encounter_id)
        q = self.db.query(ClinicalFact).filter(ClinicalFact.encounter_id == encounter_id, ClinicalFact.is_deleted == False)
        if category:
            q = q.filter(ClinicalFact.master_category == category.upper())
        if role:
            q = q.filter(ClinicalFact.professional_role == role)
        if department:
            q = q.filter(ClinicalFact.department == department)
        if review_status:
            q = q.filter(ClinicalFact.human_review_status == review_status)
        if event_status:
            q = q.filter(ClinicalFact.clinical_event_status == event_status)
        if only_conflicts:
            q = q.filter(ClinicalFact.is_conflicting == True)
        if only_uncertain:
            q = q.filter(
                (ClinicalFact.extraction_status == "UNCERTAIN") | (ClinicalFact.uncertainty_status.in_(["UNCERTAIN", "AMBIGUOUS", "ESTIMATED_FROM_CHART"]))
            )
        if document_id:
            q = q.filter(ClinicalFact.document_id == document_id)

        facts = q.order_by(ClinicalFact.clinical_event_date.asc().nullslast(), ClinicalFact.id.asc()).all()
        return [self._to_fact_response(f) for f in facts]

    def get_category_overview(self, encounter_id: int) -> List[CategorySummaryTile]:
        self._get_encounter_or_404(encounter_id)
        facts = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.encounter_id == encounter_id, ClinicalFact.is_deleted == False)
            .all()
        )
        summaries = (
            self.db.query(ClinicalReportSummary)
            .filter(
                ClinicalReportSummary.encounter_id == encounter_id,
                ClinicalReportSummary.summary_scope == "category",
                ClinicalReportSummary.is_deleted == False,
            )
            .order_by(ClinicalReportSummary.summary_version.desc())
            .all()
        )
        latest_by_cat: Dict[str, str] = {}
        for s in summaries:
            if s.scope_key not in latest_by_cat:
                latest_by_cat[s.scope_key] = s.summary_text

        by_cat: Dict[str, List[ClinicalFact]] = defaultdict(list)
        for f in facts:
            by_cat[f.master_category].append(f)

        tiles: List[CategorySummaryTile] = []
        for code, meta in MASTER_CATEGORIES.items():
            c_facts = by_cat.get(code, [])
            doc_ids = {f.document_id for f in c_facts}
            uncertain = sum(1 for f in c_facts if f.extraction_status == "UNCERTAIN" or f.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS", "ESTIMATED_FROM_CHART"})
            conflicts = sum(1 for f in c_facts if f.is_conflicting)
            pending = sum(1 for f in c_facts if f.human_review_status in {"NOT_REVIEWED", "PENDING_REVIEW", "CLARIFICATION_REQUIRED"})
            reviewed = sum(1 for f in c_facts if f.human_review_status in {"ACCEPTED", "CORRECTED"})
            re_rev = sum(1 for f in c_facts if f.human_review_status == "RE_REVIEW_REQUIRED")
            tiles.append(CategorySummaryTile(
                code=code,
                key=meta["key"],
                title=meta["title"],
                primary_reviewer=meta["primary_reviewer"],
                additional_reviewer=meta["additional_reviewer"],
                critical=meta["critical"],
                document_count=len(doc_ids),
                fact_count=len(c_facts),
                uncertain_count=uncertain,
                conflicting_count=conflicts,
                pending_review_count=pending,
                reviewed_count=reviewed,
                re_review_required_count=re_rev,
                missing_information=len(c_facts) == 0,
                latest_summary=latest_by_cat.get(code),
            ))
        return tiles

    def get_daily_records(
        self,
        encounter_id: int,
        role: Optional[str] = None,
        department: Optional[str] = None,
        category: Optional[str] = None,
        review_status: Optional[str] = None,
    ) -> List[DailyRecordGroup]:
        encounter = self._get_encounter_or_404(encounter_id)
        facts = self.list_clinical_facts(
            encounter_id=encounter_id,
            category=category,
            role=role,
            department=department,
            review_status=review_status,
        )
        grouped: Dict[str, List[ClinicalFactResponse]] = defaultdict(list)
        for f in facts:
            if f.clinical_event_date:
                day_str = f.clinical_event_date.strftime("%Y-%m-%d")
            elif encounter.admission_date:
                day_str = encounter.admission_date.strftime("%Y-%m-%d")
            else:
                day_str = "Undated"
            grouped[day_str].append(f)

        sorted_days = sorted(grouped.keys())
        result: List[DailyRecordGroup] = []
        for idx, day_str in enumerate(sorted_days, start=1):
            entries = grouped[day_str]
            roles = sorted({e.professional_role for e in entries if e.professional_role})
            depts = sorted({e.department for e in entries if e.department})
            result.append(DailyRecordGroup(
                day_date=day_str,
                day_number=idx,
                entries=entries,
                roles_represented=roles,
                departments_represented=depts,
                conflicts_count=sum(1 for e in entries if e.is_conflicting),
                uncertain_count=sum(1 for e in entries if e.extraction_status == "UNCERTAIN" or e.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS"}),
            ))
        return result

    # ------------------------------------------------------------------
    # Stage 10: Versioned Multi-Scope Summary Generation (Layer 3)
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Stage 12: Non-Destructive Layer-4 Physician Review & Bulk Gate
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # Report Export with Draft Protection (Section 31)
    # ------------------------------------------------------------------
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
