"""
SQLAlchemy 2.0 ORM Models for Multidisciplinary Clinical Document Intelligence (v3.1).
Extends existing Patient, Encounter, Document without duplicating them.
Implements 4-Layer Architecture:
  Layer 1: Document + DocumentPage (immutable original source)
  Layer 2: EvidenceSpan + ClinicalFact (immutable raw extraction)
  Layer 3: ClinicalReportSummary (versioned multi-level summaries)
  Layer 4: PhysicianReview (non-destructive review & correction audit trail)
"""

from datetime import datetime, date
from typing import Optional, Any
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, Date, DateTime, JSON,
    ForeignKey, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.db import BaseModel


class DocumentPage(BaseModel):
    """Page-level segmentation, classification, and text/OCR/table/chart persistence."""
    __tablename__ = "document_pages"

    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    page_number: Mapped[int] = mapped_column(Integer, index=True)
    page_category: Mapped[str] = mapped_column(String(80), default="unclassified", index=True)
    clinical_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    professional_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    document_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Layer 1 & 2 separate original vs preprocessed image refs
    original_image_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    processed_image_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    native_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    has_text: Mapped[bool] = mapped_column(Boolean, default=False)
    has_tables: Mapped[bool] = mapped_column(Boolean, default=False)
    has_handwriting: Mapped[bool] = mapped_column(Boolean, default=False)
    has_images: Mapped[bool] = mapped_column(Boolean, default=False)
    has_charts: Mapped[bool] = mapped_column(Boolean, default=False)

    tables_json: Mapped[Optional[list[Any]]] = mapped_column(JSON, nullable=True)
    charts_json: Mapped[Optional[list[Any]]] = mapped_column(JSON, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(40), default="EXTRACTED")

    # Relationships
    document: Mapped["Document"] = relationship("Document", backref="pages")
    evidence_spans: Mapped[list["EvidenceSpan"]] = relationship(
        "EvidenceSpan", back_populates="page", cascade="all, delete-orphan"
    )


class EvidenceSpan(BaseModel):
    """Exact source evidence coordinate / span (text offsets, bbox, table row/col, chart area)."""
    __tablename__ = "evidence_spans"

    evidence_uid: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    page_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("document_pages.id", ondelete="SET NULL"), nullable=True, index=True)
    page_number: Mapped[int] = mapped_column(Integer, default=1)

    original_text: Mapped[str] = mapped_column(Text)
    char_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    char_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bounding_box: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    table_row: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    table_col: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # native_text | ocr_text | table_cell | chart_plot | handwritten
    evidence_type: Mapped[str] = mapped_column(String(40), default="native_text")
    clinical_event_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    document: Mapped["Document"] = relationship("Document", backref="evidence_spans")
    page: Mapped[Optional["DocumentPage"]] = relationship("DocumentPage", back_populates="evidence_spans")


class ClinicalFact(BaseModel):
    """
    Layer 2 immutable extracted clinical fact mapped to Master Categories A-W,
    carrying 4 orthogonal statuses, duplicate/conflict tracking, and error origins.
    """
    __tablename__ = "clinical_facts"

    fact_uid: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    evidence_span_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("evidence_spans.id", ondelete="SET NULL"), nullable=True)

    # Master Clinical Category A through W
    master_category: Mapped[str] = mapped_column(String(5), index=True)
    fact_type: Mapped[str] = mapped_column(String(60), index=True)
    fact_label: Mapped[str] = mapped_column(String(200), default="")

    # Raw & Normalized values (raw fields are never overwritten by physician review)
    original_text: Mapped[str] = mapped_column(Text)
    original_value: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    original_unit: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    normalized_value: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    normalized_unit: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    normalized_term: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    conversion_method: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    structured_payload: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Four separate orthogonal statuses (Section 22)
    extraction_status: Mapped[str] = mapped_column(String(40), default="EXTRACTED", index=True)
    clinical_event_status: Mapped[str] = mapped_column(String(40), default="CURRENT", index=True)
    negation_status: Mapped[str] = mapped_column(String(30), default="AFFIRMED")
    uncertainty_status: Mapped[str] = mapped_column(String(40), default="CERTAIN")
    verification_status: Mapped[str] = mapped_column(String(40), default="UNVERIFIABLE", index=True)
    human_review_status: Mapped[str] = mapped_column(String(40), default="NOT_REVIEWED", index=True)

    # Temporality & Provenance
    clinical_event_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    documentation_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    source_author: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    professional_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.85)
    extraction_version: Mapped[str] = mapped_column(String(50), default="ci-v3.1")
    parser_version: Mapped[str] = mapped_column(String(50), default="multiformat-v1")

    # Duplicate & Contradiction Management (Section 17)
    duplicate_group_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    is_duplicate_mention: Mapped[bool] = mapped_column(Boolean, default=False)
    conflict_group_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    is_conflicting: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    conflict_details: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Review assignment & Error Origin (Sections 21 & 25)
    assigned_reviewer_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    assigned_reviewer_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    error_origins: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # Latest reviewed overlay reference (does not mutate original_* columns)
    reviewed_value: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    reviewed_category: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)

    # Relationships
    document: Mapped["Document"] = relationship("Document", backref="clinical_facts")
    evidence_span: Mapped[Optional["EvidenceSpan"]] = relationship("EvidenceSpan")


class PhysicianReview(BaseModel):
    """Layer 4 non-destructive physician review & correction history record."""
    __tablename__ = "physician_reviews"

    review_uid: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), index=True)

    # fact | claim | document | category | daily | summary
    target_type: Mapped[str] = mapped_column(String(40), index=True)
    target_id: Mapped[int] = mapped_column(Integer, index=True)

    reviewer_id: Mapped[str] = mapped_column(String(100))
    reviewer_name: Mapped[str] = mapped_column(String(200))
    reviewer_role: Mapped[str] = mapped_column(String(100))

    original_value: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    reviewed_value: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # ACCEPT | CORRECT | REJECT | MARK_UNCERTAIN | NOT_APPLICABLE | REQUEST_CLARIFICATION | ASSIGN_SPECIALIST | ESCALATE
    decision: Mapped[str] = mapped_column(String(50), index=True)
    correction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    assigned_to_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    evidence_span_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("evidence_spans.id", ondelete="SET NULL"), nullable=True)
    review_version: Mapped[int] = mapped_column(Integer, default=1)


class ProcessingJob(BaseModel):
    """Durable stage-level job tracking supporting idempotent retry per stage."""
    __tablename__ = "processing_jobs"

    job_uid: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(50), index=True)
    # PENDING | RUNNING | COMPLETED | PARTIAL | FAILED | SKIPPED
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrics_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    document: Mapped["Document"] = relationship("Document", backref="processing_jobs")


class ClinicalReportSummary(BaseModel):
    """Layer 3 versioned multi-level summaries (document, category, daily, encounter, longitudinal, discharge_draft)."""
    __tablename__ = "clinical_report_summaries"

    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=True, index=True)
    document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)

    # document | category | daily | encounter | longitudinal | discharge_draft
    summary_scope: Mapped[str] = mapped_column(String(40), index=True)
    scope_key: Mapped[str] = mapped_column(String(100), default="all", index=True)

    summary_text: Mapped[str] = mapped_column(Text)
    source_fact_ids: Mapped[Optional[list[int]]] = mapped_column(JSON, nullable=True)
    evidence_refs: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    includes_unreviewed: Mapped[bool] = mapped_column(Boolean, default=True)
    unresolved_contradictions_count: Mapped[int] = mapped_column(Integer, default=0)

    model_version: Mapped[str] = mapped_column(String(100), default="deterministic-evidence-synthesizer-v1")
    prompt_version: Mapped[str] = mapped_column(String(100), default="SUMMARY_SYNTH_V1")
    summary_version: Mapped[int] = mapped_column(Integer, default=1)
    verification_status: Mapped[str] = mapped_column(String(40), default="PENDING")
    review_status: Mapped[str] = mapped_column(String(40), default="NOT_REVIEWED")


Index("idx_clinical_facts_enc_cat", ClinicalFact.encounter_id, ClinicalFact.master_category)
Index("idx_processing_jobs_doc_stage", ProcessingJob.document_id, ProcessingJob.stage)
