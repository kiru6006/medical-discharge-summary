"""
SQLAlchemy 2.0 ORM Models for HIS Patient Registration, IPD/OPD Management,
Care Team Authorization, Manual Clinical Notes, and Dataset Import Provenance (v3.2).
Reuses existing Patient, Encounter, Document, ClinicalFact, DischargeSummary, etc.
"""

from datetime import datetime, date
from typing import Optional, Any
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, Date, DateTime, JSON,
    ForeignKey, Index, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class WorkspaceBaseModel(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)


class Organization(WorkspaceBaseModel):
    __tablename__ = "organizations"

    org_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class Department(WorkspaceBaseModel):
    __tablename__ = "departments"

    organization_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    dept_code: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(150))
    specialty: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    organization: Mapped["Organization"] = relationship("Organization", backref="departments")


class HealthcareProfessional(WorkspaceBaseModel):
    __tablename__ = "healthcare_professionals"

    professional_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    organization_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    department_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    professional_role: Mapped[str] = mapped_column(String(80), index=True)
    specialty: Mapped[str] = mapped_column(String(100), default="cardiology")
    access_all_org_patients: Mapped[bool] = mapped_column(Boolean, default=False)
    is_researcher: Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    demo_secret_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    review_responsibilities: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")

    organization: Mapped["Organization"] = relationship("Organization", backref="professionals")
    department: Mapped[Optional["Department"]] = relationship("Department", backref="professionals")


class PhysicianSession(WorkspaceBaseModel):
    """Server-side validated session token (never trusts client-supplied physician/org IDs)."""
    __tablename__ = "physician_sessions"

    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    professional_id: Mapped[int] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    professional: Mapped["HealthcareProfessional"] = relationship("HealthcareProfessional")


class CareTeamAssignment(WorkspaceBaseModel):
    """Many-to-many clinician <-> encounter assignment enforcing patient/encounter access."""
    __tablename__ = "care_team_assignments"

    assignment_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), index=True)
    professional_id: Mapped[int] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="CASCADE"), index=True)
    role_in_encounter: Mapped[str] = mapped_column(String(80))  # primary_treating | admitting | consulting | nursing | dietitian | pharmacist
    access_scope: Mapped[str] = mapped_column(String(40), default="FULL_CLINICAL")  # FULL_CLINICAL | READ_WRITE_NOTES | READ_ONLY
    review_responsibility: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)

    professional: Mapped["HealthcareProfessional"] = relationship("HealthcareProfessional", backref="assignments")


class InpatientAdmission(WorkspaceBaseModel):
    """Lightweight IPD admission extension linked 1:1 to an inpatient Encounter."""
    __tablename__ = "inpatient_admissions"

    admission_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), unique=True, index=True)
    admission_datetime: Mapped[datetime] = mapped_column(DateTime)
    # EMERGENCY | PLANNED | REFERRAL | TRANSFER | READMISSION
    admission_type: Mapped[str] = mapped_column(String(50), default="EMERGENCY")
    reason_for_admission: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    referring_physician: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    admitting_physician_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="SET NULL"), nullable=True)
    treating_physician_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="SET NULL"), nullable=True)
    ward: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    room: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    bed: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    initial_assessment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # ADMISSION_PENDING | ADMITTED | UNDER_OBSERVATION | TRANSFERRED | DISCHARGE_PLANNED | DISCHARGED | CANCELLED
    admission_status: Mapped[str] = mapped_column(String(40), default="ADMITTED", index=True)
    discharge_condition: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    discharge_advice: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    discharged_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    encounter: Mapped["Encounter"] = relationship("Encounter", backref="inpatient_admission")


class OutpatientConsultation(WorkspaceBaseModel):
    """OPD consultation extension linked 1:1 to an outpatient Encounter."""
    __tablename__ = "outpatient_consultations"

    consultation_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), unique=True, index=True)
    consultation_datetime: Mapped[datetime] = mapped_column(DateTime)
    # FIRST | FOLLOW_UP | SPECIALIST | POST_DISCHARGE | INVESTIGATION_REVIEW | REFERRAL
    visit_type: Mapped[str] = mapped_column(String(50), default="FIRST")
    consulting_physician_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="SET NULL"), nullable=True)
    referral_source: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    chief_complaints: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consultation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    vitals_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    clinical_assessment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    documented_diagnosis: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    investigations_ordered: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    medications_prescribed: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    treatment_advice: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    # REGISTERED | WAITING | IN_CONSULTATION | INVESTIGATIONS_PENDING | REVIEW_PENDING | COMPLETED | CANCELLED
    visit_status: Mapped[str] = mapped_column(String(40), default="REGISTERED", index=True)

    encounter: Mapped["Encounter"] = relationship("Encounter", backref="outpatient_consultation")


class ClinicalNoteEntry(WorkspaceBaseModel):
    """
    Manual clinical note entry (Section 21).
    Supports drafts, finalized notes, version history, and non-destructive amendments.
    Finalized notes cannot be overwritten — corrections create a new amendment version.
    """
    __tablename__ = "clinical_note_entries"

    note_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    encounter_id: Mapped[int] = mapped_column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("healthcare_professionals.id", ondelete="SET NULL"), nullable=True)
    author_name: Mapped[str] = mapped_column(String(200))
    professional_role: Mapped[str] = mapped_column(String(80))
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    template_type: Mapped[str] = mapped_column(String(60), index=True)
    master_category: Mapped[str] = mapped_column(String(5), default="S", index=True)
    title: Mapped[str] = mapped_column(String(250))
    content: Mapped[str] = mapped_column(Text)
    structured_sections: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    event_datetime: Mapped[datetime] = mapped_column(DateTime, index=True)

    # DRAFT | FINALIZED | AMENDED
    note_status: Mapped[str] = mapped_column(String(30), default="DRAFT", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_note_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("clinical_note_entries.id", ondelete="SET NULL"), nullable=True)
    amendment_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class DatasetImportRecord(WorkspaceBaseModel):
    """Provenance and validation ledger for Synthea, UCI Heart Disease, FHIR & CSV imports (Section 26)."""
    __tablename__ = "dataset_import_records"

    import_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    organization_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    dataset_name: Mapped[str] = mapped_column(String(150), index=True)
    adapter_type: Mapped[str] = mapped_column(String(60))  # uci_heart_csv | synthea_csv | fhir_bundle | generic_csv
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    dataset_version: Mapped[str] = mapped_column(String(80), default="1.0")
    license: Mapped[str] = mapped_column(String(200), default="CC BY 4.0 / Synthetic")
    source_checksum: Mapped[str] = mapped_column(String(64), index=True)
    source_schema: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    mapping_version: Mapped[str] = mapped_column(String(60), default="v1.0")
    data_category: Mapped[str] = mapped_column(String(60), default="PUBLIC_DATASET")
    is_dry_run: Mapped[bool] = mapped_column(Boolean, default=False)

    records_total: Mapped[int] = mapped_column(Integer, default=0)
    records_imported: Mapped[int] = mapped_column(Integer, default=0)
    records_skipped_duplicate: Mapped[int] = mapped_column(Integer, default=0)
    records_failed: Mapped[int] = mapped_column(Integer, default=0)
    validation_errors: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    id_mappings: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="COMPLETED", index=True)


Index("idx_care_team_enc_prof", CareTeamAssignment.encounter_id, CareTeamAssignment.professional_id)
Index("idx_care_team_pat_prof", CareTeamAssignment.patient_id, CareTeamAssignment.professional_id)
