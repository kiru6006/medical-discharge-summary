"""Pydantic v2 schemas for HIS Auth, Physician Dashboard, IPD/OPD, Patient 360°, Notes & Dataset Imports."""

from datetime import datetime, date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    username: str
    demo_pin: Optional[str] = None


class ClinicianProfileResponse(BaseModel):
    id: int
    professional_uid: str
    username: str
    display_name: str
    email: Optional[str] = None
    organization_id: int
    organization_name: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    professional_role: str
    specialty: str
    access_all_org_patients: bool = False
    is_researcher: bool = False
    is_admin: bool = False
    review_responsibilities: List[str] = []
    assigned_patients_count: int = 0
    assigned_encounters_count: int = 0


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    clinician: ClinicianProfileResponse


class PhysicianDashboardResponse(BaseModel):
    clinician: ClinicianProfileResponse
    my_assigned_patients_count: int
    active_ipd_admissions_count: int
    todays_opd_consultations_count: int
    scheduled_followups_count: int
    pending_reviews_count: int
    unresolved_discrepancies_count: int
    recent_documents: List[Dict[str, Any]]
    recent_activity: List[Dict[str, Any]]


class DirectoryPatientItem(BaseModel):
    id: int
    mrn: str
    name: str
    age: int
    gender: str
    data_source: str
    external_source_id: Optional[str] = None
    latest_encounter_id: Optional[int] = None
    encounter_type: Optional[str] = None  # IPD | OPD
    clinical_reason: Optional[str] = None
    assigned_physician: Optional[str] = None
    department: Optional[str] = None
    last_updated: datetime
    encounter_status: Optional[str] = None
    review_status: str = "NOT_REVIEWED"
    document_count: int = 0
    ward_bed: Optional[str] = None
    follow_up_date: Optional[date] = None


class DirectoryPatientsResponse(BaseModel):
    items: List[DirectoryPatientItem]
    total: int
    page: int
    page_size: int
    has_next: bool


class DuplicateCandidate(BaseModel):
    id: int
    mrn: str
    name: str
    age: int
    gender: str
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    match_reason: str


class WorkspaceRegisterPatientRequest(BaseModel):
    # Optional existing patient attachment (Scenario 2: avoids duplicate permanent Patient!)
    existing_patient_mrn: Optional[str] = None
    confirm_not_duplicate: bool = False

    # Basic Demographics
    mrn: Optional[str] = None
    name: str = Field(..., min_length=2)
    age: Optional[int] = Field(None, ge=0, le=130)
    date_of_birth: Optional[date] = None
    gender: str
    blood_group: Optional[str] = None
    preferred_language: Optional[str] = None

    # Contact
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relationship: Optional[str] = None

    # Administrative
    registration_source: str = "OPD_DESK"
    assigned_physician_id: Optional[int] = None
    department: str = "Cardiology"
    data_source: str = "MANUAL_ENTRY"

    # Optional Clinical Background (Unknown stays unknown!)
    known_allergies: Optional[List[str]] = None
    past_medical_history: Optional[str] = None
    past_surgical_history: Optional[str] = None
    existing_medications: Optional[List[Dict[str, str]]] = None
    risk_factors: Optional[List[str]] = None

    # Initial Encounter (OPD or IPD)
    create_initial_encounter: bool = True
    encounter_mode: str = "OPD"  # OPD | IPD
    reason_for_visit: Optional[str] = None
    chief_complaint: Optional[str] = None

    # OPD-specific
    visit_type: str = "FIRST"
    referral_source: Optional[str] = None
    follow_up_date: Optional[date] = None

    # IPD-specific
    admission_type: str = "EMERGENCY"
    ward: Optional[str] = None
    room: Optional[str] = None
    bed: Optional[str] = None
    initial_assessment: Optional[str] = None


class CreateWorkspaceEncounterRequest(BaseModel):
    encounter_mode: str = "OPD"  # OPD | IPD
    department: str = "Cardiology"
    assigned_physician_id: Optional[int] = None
    start_date: Optional[date] = None
    reason_for_visit: Optional[str] = None
    chief_complaint: Optional[str] = None

    # OPD fields
    visit_type: str = "FOLLOW_UP"
    referral_source: Optional[str] = None
    clinical_assessment: Optional[str] = None
    documented_diagnosis: Optional[str] = None
    treatment_advice: Optional[str] = None
    follow_up_date: Optional[date] = None
    vitals_json: Optional[Dict[str, Any]] = None

    # IPD fields
    admission_type: str = "PLANNED"
    referring_physician: Optional[str] = None
    ward: Optional[str] = None
    room: Optional[str] = None
    bed: Optional[str] = None
    initial_assessment: Optional[str] = None


class ConvertOPDToIPDRequest(BaseModel):
    admission_type: str = "EMERGENCY"
    reason_for_admission: str
    ward: str = "CCU-1"
    room: Optional[str] = "R-101"
    bed: str = "Bed-04"
    initial_assessment: Optional[str] = None
    treating_physician_id: Optional[int] = None


class AdmitEncounterRequest(BaseModel):
    admission_type: str = "EMERGENCY"
    ward: str
    room: Optional[str] = None
    bed: str
    reason_for_admission: Optional[str] = None
    initial_assessment: Optional[str] = None
    treating_physician_id: Optional[int] = None


class DischargeEncounterRequest(BaseModel):
    discharge_date: Optional[date] = None
    discharge_condition: str = "Hemodynamically stable"
    discharge_advice: Optional[str] = None
    follow_up_date: Optional[date] = None


class CompleteOPDRequest(BaseModel):
    clinical_assessment: Optional[str] = None
    documented_diagnosis: Optional[str] = None
    treatment_advice: Optional[str] = None
    follow_up_date: Optional[date] = None
    visit_status: str = "COMPLETED"


class CareTeamAssignRequest(BaseModel):
    professional_id: int
    role_in_encounter: str = "consulting"
    access_scope: str = "FULL_CLINICAL"
    review_responsibility: Optional[str] = None


class ClinicalNoteCreateRequest(BaseModel):
    template_type: str = "daily_progress_note"
    master_category: Optional[str] = None
    title: str
    content: str
    structured_sections: Optional[Dict[str, Any]] = None
    event_datetime: Optional[datetime] = None
    finalize: bool = False


class ClinicalNoteAmendRequest(BaseModel):
    content: str
    amendment_reason: str = Field(..., min_length=3)
    structured_sections: Optional[Dict[str, Any]] = None


class DatasetImportRequest(BaseModel):
    adapter_type: str = "uci_heart_csv"  # uci_heart_csv | synthea_csv | fhir_bundle | generic_csv
    dataset_name: str = "UCI Heart Disease Dataset"
    source_url: Optional[str] = "https://archive.ics.uci.edu/dataset/45/heart+disease"
    dataset_version: str = "1.0"
    license: str = "CC BY 4.0"
    payload_text: str
    dry_run: bool = False
    assign_to_current_physician: bool = True
