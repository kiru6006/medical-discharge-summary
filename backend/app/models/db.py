from datetime import datetime, date
from typing import Optional, Any
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, Date, DateTime, JSON,
    ForeignKey, Index, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class BaseModel(Base):
    """Abstract base model with standard tracking columns."""
    __abstract__ = True

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class Patient(BaseModel):
    """Patient demographics and identifiers."""
    __tablename__ = "patients"

    mrn: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(20))
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    blood_group: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Referral & Insurance metadata (NEW in v2.1)
    referring_doctor: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    referring_hospital: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    insurance_provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    insurance_policy_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # NEW in v3.2: HIS Organization, Provenance, Registration & Baseline Background
    organization_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    primary_physician_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id"), nullable=True, index=True)
    primary_department_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("departments.id"), nullable=True)
    preferred_language: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    emergency_contact_relationship: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    registration_source: Mapped[Optional[str]] = mapped_column(String(60), default="OPD_DESK", nullable=True)
    registration_status: Mapped[str] = mapped_column(String(40), default="ACTIVE")
    known_allergies: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    past_medical_history_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    past_surgical_history_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risk_factors_summary: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    # SYNTHETIC | PUBLIC_DATASET | RESTRICTED_RESEARCH_DATASET | AUTHORIZED_CLINICAL_RECORD | MANUAL_ENTRY
    data_source: Mapped[str] = mapped_column(String(50), default="SYNTHETIC", index=True)
    external_source_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    external_dataset_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    # Relationships
    encounters: Mapped[list["Encounter"]] = relationship(
        "Encounter", back_populates="patient", cascade="all, delete-orphan"
    )


class Encounter(BaseModel):
    """Hospital admission/visit encounter."""
    __tablename__ = "encounters"

    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id"), index=True)
    admission_date: Mapped[date] = mapped_column(Date)
    discharge_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    # Status: active | discharged | summary_draft | summary_approved

    # Encounter Type (NEW in v2.1): inpatient | outpatient_consultation | follow_up
    encounter_type: Mapped[str] = mapped_column(String(50), default="inpatient", index=True)

    primary_diagnosis: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    secondary_diagnoses: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    admitting_doctor: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    department: Mapped[str] = mapped_column(String(100), default="Cardiology")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # NEW in v3.2: HIS Encounter linkage (OPD->IPD referral, Physician, Org, Controlled Status)
    organization_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    department_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("departments.id"), nullable=True)
    primary_physician_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id"), nullable=True, index=True)
    referring_encounter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("encounters.id"), nullable=True, index=True)
    reason_for_visit: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chief_complaint: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    clinical_status_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    data_source: Mapped[str] = mapped_column(String(50), default="SYNTHETIC", index=True)

    # Relationships
    patient: Mapped["Patient"] = relationship("Patient", back_populates="encounters")
    documents: Mapped[list["Document"]] = relationship(
        "Document", back_populates="encounter", cascade="all, delete-orphan"
    )
    medications: Mapped[list["Medication"]] = relationship(
        "Medication", back_populates="encounter", cascade="all, delete-orphan"
    )
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(
        "TimelineEvent", back_populates="encounter", cascade="all, delete-orphan"
    )
    discharge_summaries: Mapped[list["DischargeSummary"]] = relationship(
        "DischargeSummary", back_populates="encounter", cascade="all, delete-orphan"
    )
    examination_findings: Mapped[Optional["ExaminationFindings"]] = relationship(
        "ExaminationFindings", back_populates="encounter", uselist=False, cascade="all, delete-orphan"
    )


class Document(BaseModel):
    """Uploaded medical records, reports, and scans."""
    __tablename__ = "documents"

    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id"), index=True)
    file_name: Mapped[str] = mapped_column(String(500))
    file_path: Mapped[str] = mapped_column(String(1000))
    file_type: Mapped[str] = mapped_column(String(20))  # pdf | jpeg | png
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    document_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # External records tagging (NEW in v2.1)
    source_hospital: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    document_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_external: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    # NEW in v2.5: Hospital source detection metadata
    source_hospital_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_hospital_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source_hospital_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    hospital_detection_method: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    hospital_detection_confidence: Mapped[Optional[float]] = mapped_column(Float, default=1.0, nullable=True)

    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    # Status: pending | processing | completed | failed | low_quality
    extraction_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # NEW in v2.3 & v2.4: Table parsing, extraction method telemetry & audit
    structured_tables: Mapped[Optional[list[Any]]] = mapped_column(JSON, nullable=True)
    extraction_method: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    extracted_char_count: Mapped[Optional[int]] = mapped_column(Integer, default=0, nullable=True)
    extraction_attempts: Mapped[Optional[list[Any]]] = mapped_column(JSON, nullable=True)

    # NEW in v3.1: Clinical Document Intelligence metadata, provenance & lifecycle
    checksum_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    clinical_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    author_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    professional_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    clinical_event_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    uploading_user: Mapped[Optional[str]] = mapped_column(String(200), default="Dr. K. S. Sharma", nullable=True)
    processing_status: Mapped[str] = mapped_column(String(40), default="UPLOADED", index=True)
    review_status: Mapped[str] = mapped_column(String(40), default="NOT_REVIEWED", index=True)
    quarantine_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    has_handwriting: Mapped[bool] = mapped_column(Boolean, default=False)
    has_tables: Mapped[bool] = mapped_column(Boolean, default=False)
    has_charts: Mapped[bool] = mapped_column(Boolean, default=False)
    security_flags: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # Relationships
    encounter: Mapped["Encounter"] = relationship("Encounter", back_populates="documents")
    extracted_data: Mapped[list["ExtractedData"]] = relationship(
        "ExtractedData", back_populates="document", cascade="all, delete-orphan"
    )


class ExtractedData(BaseModel):
    """Structured extraction records generated by the AI pipeline."""
    __tablename__ = "extracted_data"

    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id"), index=True)
    data_type: Mapped[str] = mapped_column(String(50), index=True)
    # Types: diagnosis | procedure | medication | lab_result | vital_sign | echo_finding | cath_finding | etc.
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float)
    verified_by_doctor: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    original_text_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # NEW in v2.3 & v2.4: Extraction sanity warnings
    extraction_warnings: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # NEW in v2.5: Category Mapping & Doctor Confirmation Gate
    target_category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    acceptance_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    # Status: pending | accepted | rejected | modified
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    accepted_by: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    document: Mapped["Document"] = relationship("Document", back_populates="extracted_data")


class SystemSetting(BaseModel):
    """System-level configuration parameters."""
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[str] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class ExaminationFindings(BaseModel):
    """Structured physical examination findings entered during consultation (NEW in v2.1)."""
    __tablename__ = "examination_findings"

    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id"), unique=True, index=True)

    # Vitals
    bp_systolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bp_diastolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    heart_rate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    spo2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    respiratory_rate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    height_cm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bmi: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Cardiovascular Examination
    heart_sounds: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    murmurs: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    jvp: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pedal_edema: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Respiratory Examination
    breath_sounds: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    added_sounds: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # General Physical Examination
    pallor: Mapped[bool] = mapped_column(Boolean, default=False)
    cyanosis: Mapped[bool] = mapped_column(Boolean, default=False)
    clubbing: Mapped[bool] = mapped_column(Boolean, default=False)
    lymphadenopathy: Mapped[bool] = mapped_column(Boolean, default=False)

    # Free-text Additional Findings
    additional_findings: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    encounter: Mapped["Encounter"] = relationship("Encounter", back_populates="examination_findings")


class Medication(BaseModel):
    """Medication profile and reconciliation entries."""
    __tablename__ = "medications"

    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id"), index=True)
    drug_name: Mapped[str] = mapped_column(String(200))
    generic_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    dose: Mapped[str] = mapped_column(String(100))
    frequency: Mapped[str] = mapped_column(String(100))  # OD, BD, TID, QID, SOS, HS
    route: Mapped[str] = mapped_column(String(50))  # Oral, IV, SC, IM, Topical, Inhaled
    status: Mapped[str] = mapped_column(String(20))  # continued | new | stopped | modified
    reason_for_change: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    previous_dose: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    stop_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    source_document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id"), nullable=True)
    verified_by_doctor: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    encounter: Mapped["Encounter"] = relationship("Encounter", back_populates="medications")


class TimelineEvent(BaseModel):
    """Chronological event across hospital course."""
    __tablename__ = "timeline_events"

    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id"), index=True)
    event_datetime: Mapped[datetime] = mapped_column(DateTime, index=True)
    event_type: Mapped[str] = mapped_column(String(50))
    # Types: admission | procedure | lab | medication_change | imaging | consultation | vital_alert | complication | discharge | external_event
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # info | warning | critical
    source_document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id"), nullable=True)

    # Relationships
    encounter: Mapped["Encounter"] = relationship("Encounter", back_populates="timeline_events")


class DischargeSummary(BaseModel):
    """Generated and reviewed discharge summary or consultation summary document."""
    __tablename__ = "discharge_summaries"

    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | reviewed | approved

    # Summary Type (NEW in v2.1): discharge | consultation
    summary_type: Mapped[str] = mapped_column(String(50), default="discharge", index=True)

    approved_by: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    llm_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    llm_provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    generation_time_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    flags_count: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    encounter: Mapped["Encounter"] = relationship("Encounter", back_populates="discharge_summaries")
    sections: Mapped[list["SummarySection"]] = relationship(
        "SummarySection", back_populates="summary", cascade="all, delete-orphan"
    )


class SummarySection(BaseModel):
    """Individual section of a discharge summary or consultation summary."""
    __tablename__ = "summary_sections"

    summary_id: Mapped[int] = mapped_column(Integer, ForeignKey("discharge_summaries.id"), index=True)
    section_key: Mapped[str] = mapped_column(String(50))
    section_title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer)
    priority: Mapped[str] = mapped_column(String(20), default="standard", index=True)  # critical | high | medium | standard
    section_format: Mapped[str] = mapped_column(String(30), default="text")  # text | table | structured_form
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    edited_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    auto_promoted: Mapped[bool] = mapped_column(Boolean, default=False)
    original_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    flags: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # Relationships
    summary: Mapped["DischargeSummary"] = relationship("DischargeSummary", back_populates="sections")
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(
        "EvidenceLink", back_populates="section", cascade="all, delete-orphan"
    )


class EvidenceLink(BaseModel):
    """Sentence-level grounding link back to source text."""
    __tablename__ = "evidence_links"

    section_id: Mapped[int] = mapped_column(Integer, ForeignKey("summary_sections.id"), index=True)
    sentence_index: Mapped[int] = mapped_column(Integer)
    source_document_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("documents.id"), nullable=True)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_text: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)

    # Relationships
    section: Mapped["SummarySection"] = relationship("SummarySection", back_populates="evidence_links")


class AuditLog(Base):
    """Immutable audit trail for all operations and clinical changes."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)
    actor: Mapped[str] = mapped_column(String(200))  # e.g. "Dr. Ramesh" or "SYSTEM"
    action: Mapped[str] = mapped_column(String(50), index=True)
    # Actions: create | update | delete | generate | approve | reject | upload | extract | verify | register | export
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    # Types: patient | encounter | document | extracted_data | examination_findings | medication | discharge_summary | summary_section
    entity_id: Mapped[int] = mapped_column(Integer)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    before_state: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    after_state: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    extra_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)


# Multi-column indexes
Index("idx_timeline_encounter_datetime", TimelineEvent.encounter_id, TimelineEvent.event_datetime)
Index("idx_audit_entity", AuditLog.entity_type, AuditLog.entity_id)

# Verification & Research models (NEW in Phase 1)
from app.verification.models import (
    SummaryClaim,
    ClaimEvidence,
    VerificationResult,
    Experiment,
    ExperimentResult,
    GoldStandardAnnotation,
)

# Clinical Document Intelligence models (NEW in v3.1)
from app.clinical_intelligence.models import (
    DocumentPage,
    EvidenceSpan,
    ClinicalFact,
    PhysicianReview,
    ProcessingJob,
    ClinicalReportSummary,
)

# HIS Clinical Workspace & Dataset Provenance models (NEW in v3.2)
from app.clinical_workspace.models import (
    Organization,
    Department,
    HealthcareProfessional,
    PhysicianSession,
    CareTeamAssignment,
    InpatientAdmission,
    OutpatientConsultation,
    ClinicalNoteEntry,
    DatasetImportRecord,
)

