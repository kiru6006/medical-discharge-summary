"""Pydantic v2 schemas for Clinical Document Intelligence API contracts."""

from datetime import datetime, date
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field


class DocumentPageResponse(BaseModel):
    id: int
    document_id: int
    page_number: int
    page_category: str
    clinical_department: Optional[str] = None
    professional_role: Optional[str] = None
    document_date: Optional[date] = None
    original_image_path: Optional[str] = None
    processed_image_path: Optional[str] = None
    native_text: Optional[str] = None
    ocr_text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    has_text: bool = False
    has_tables: bool = False
    has_handwriting: bool = False
    has_images: bool = False
    has_charts: bool = False
    tables_json: Optional[list[Any]] = None
    charts_json: Optional[list[Any]] = None
    extraction_status: str

    model_config = ConfigDict(from_attributes=True)


class EvidenceSpanResponse(BaseModel):
    id: int
    evidence_uid: str
    document_id: int
    page_id: Optional[int] = None
    page_number: int
    original_text: str
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    bounding_box: Optional[dict[str, Any]] = None
    table_row: Optional[int] = None
    table_col: Optional[int] = None
    evidence_type: str
    clinical_event_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ProcessingJobResponse(BaseModel):
    id: int
    job_uid: str
    document_id: int
    stage: str
    status: str
    retry_count: int = 0
    error_details: Optional[str] = None
    metrics_json: Optional[dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ClinicalDocumentResponse(BaseModel):
    id: int
    encounter_id: int
    file_name: str
    file_path: str
    file_type: str
    file_size_bytes: int
    page_count: Optional[int] = None
    document_type: Optional[str] = None
    checksum_sha256: Optional[str] = None
    clinical_department: Optional[str] = None
    author_name: Optional[str] = None
    professional_role: Optional[str] = None
    document_date: Optional[date] = None
    clinical_event_date: Optional[date] = None
    uploading_user: Optional[str] = None
    processing_status: str = "UPLOADED"
    review_status: str = "NOT_REVIEWED"
    extraction_status: str = "pending"
    extraction_error: Optional[str] = None
    quarantine_reason: Optional[str] = None
    has_handwriting: bool = False
    has_tables: bool = False
    has_charts: bool = False
    security_flags: Optional[list[str]] = None
    source_hospital_name: Optional[str] = None
    is_external: bool = False
    is_duplicate_upload: bool = False
    facts_count: int = 0
    created_at: datetime
    jobs: list[ProcessingJobResponse] = []

    model_config = ConfigDict(from_attributes=True)


class ClinicalFactResponse(BaseModel):
    id: int
    fact_uid: str
    patient_id: int
    encounter_id: int
    document_id: int
    evidence_span_id: Optional[int] = None
    master_category: str
    master_category_title: Optional[str] = None
    fact_type: str
    fact_label: str
    original_text: str
    original_value: Optional[str] = None
    original_unit: Optional[str] = None
    normalized_value: Optional[str] = None
    normalized_unit: Optional[str] = None
    normalized_term: Optional[str] = None
    conversion_method: Optional[str] = None
    structured_payload: Optional[dict[str, Any]] = None
    extraction_status: str
    clinical_event_status: str
    negation_status: str
    uncertainty_status: str
    verification_status: str
    human_review_status: str
    clinical_event_date: Optional[datetime] = None
    documentation_date: Optional[datetime] = None
    source_author: Optional[str] = None
    professional_role: Optional[str] = None
    department: Optional[str] = None
    extraction_confidence: float
    extraction_version: str
    parser_version: str
    duplicate_group_id: Optional[str] = None
    is_duplicate_mention: bool = False
    conflict_group_id: Optional[str] = None
    is_conflicting: bool = False
    conflict_details: Optional[dict[str, Any]] = None
    assigned_reviewer_role: Optional[str] = None
    assigned_reviewer_name: Optional[str] = None
    error_origins: Optional[list[str]] = None
    reviewed_value: Optional[str] = None
    reviewed_category: Optional[str] = None
    evidence_span: Optional[EvidenceSpanResponse] = None
    document_name: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CategorySummaryTile(BaseModel):
    code: str
    key: str
    title: str
    primary_reviewer: str
    additional_reviewer: str
    critical: bool
    document_count: int
    fact_count: int
    uncertain_count: int
    conflicting_count: int
    pending_review_count: int
    reviewed_count: int
    re_review_required_count: int
    missing_information: bool
    latest_summary: Optional[str] = None


class DailyRecordGroup(BaseModel):
    day_date: str
    day_number: int
    entries: list[ClinicalFactResponse]
    roles_represented: list[str]
    departments_represented: list[str]
    conflicts_count: int
    uncertain_count: int


class PhysicianReviewCreate(BaseModel):
    encounter_id: int
    target_type: str  # fact | claim | document | category | daily | summary
    target_id: int
    reviewer_id: str = "dr_sharma_01"
    reviewer_name: str = "Dr. K. S. Sharma"
    reviewer_role: str = "cardiologist"
    decision: str  # ACCEPT | CORRECT | REJECT | MARK_UNCERTAIN | NOT_APPLICABLE | REQUEST_CLARIFICATION | ASSIGN_SPECIALIST | ESCALATE
    reviewed_value: Optional[dict[str, Any]] = None
    correction_reason: Optional[str] = None
    assigned_to_role: Optional[str] = None


class BulkReviewRequest(BaseModel):
    encounter_id: int
    fact_ids: list[int]
    reviewer_id: str = "dr_sharma_01"
    reviewer_name: str = "Dr. K. S. Sharma"
    reviewer_role: str = "cardiologist"
    decision: str = "ACCEPT"
    correction_reason: Optional[str] = None


class BulkReviewResponse(BaseModel):
    accepted_ids: list[int]
    blocked_high_risk_ids: list[int]
    message: str


class PhysicianReviewResponse(BaseModel):
    id: int
    review_uid: str
    patient_id: int
    encounter_id: int
    target_type: str
    target_id: int
    reviewer_id: str
    reviewer_name: str
    reviewer_role: str
    original_value: Optional[dict[str, Any]] = None
    reviewed_value: Optional[dict[str, Any]] = None
    decision: str
    correction_reason: Optional[str] = None
    assigned_to_role: Optional[str] = None
    review_version: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateClinicalSummaryRequest(BaseModel):
    summary_scope: str = "encounter"  # document | category | daily | encounter | longitudinal | discharge_draft
    scope_key: str = "all"
    document_id: Optional[int] = None


class ClinicalReportSummaryResponse(BaseModel):
    id: int
    patient_id: int
    encounter_id: Optional[int] = None
    document_id: Optional[int] = None
    summary_scope: str
    scope_key: str
    summary_text: str
    source_fact_ids: list[int] = []
    evidence_refs: list[dict[str, Any]] = []
    includes_unreviewed: bool = True
    unresolved_contradictions_count: int = 0
    model_version: str
    prompt_version: str
    summary_version: int
    verification_status: str
    review_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResolveQuarantineRequest(BaseModel):
    action: str  # CONFIRM_ASSIGN | REJECT_DELETE
    reviewer_name: str = "Dr. K. S. Sharma"
    reason: str


class RetryStageRequest(BaseModel):
    stage: str


class ExportReportResponse(BaseModel):
    report_type: str
    report_version: int
    generated_at: datetime
    patient_mrn: str
    patient_name: str
    encounter_id: int
    review_status: str
    is_draft: bool
    draft_warning: Optional[str] = None
    unresolved_issues: list[str]
    source_documents: list[dict[str, Any]]
    reviewer_details: list[dict[str, Any]]
    content_markdown: str
