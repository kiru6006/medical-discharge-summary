"""Document upload, security validation, parsing, quarantine & stage retries."""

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


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class IngestionServiceMixin:
    db: Session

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

