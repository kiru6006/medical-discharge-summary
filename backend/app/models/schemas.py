from datetime import datetime, date
from typing import Optional, Any, Generic, TypeVar, Union, Dict, List
from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base Pydantic schema with ORM mode enabled."""
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)


class PaginatedResponse(BaseSchema, Generic[T]):
    """Standard paginated list wrapper."""
    items: list[T]
    total: int
    page: int
    page_size: int
    has_next: bool


# ----------------------------------------------------
# System & Health Schemas
# ----------------------------------------------------

class HealthResponse(BaseSchema):
    status: str = "ok"
    version: str = "2.1.0"
    db: str = "connected"
    llm: str = "available"


class SystemConfigResponse(BaseSchema):
    environment: str
    llm_provider: str
    storage: str
    version: str


# ----------------------------------------------------
# Patient Schemas
# ----------------------------------------------------

class PatientBase(BaseSchema):
    mrn: str
    name: str
    age: int
    gender: str
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    referring_doctor: Optional[str] = None
    referring_hospital: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_policy_number: Optional[str] = None


class PatientCreate(PatientBase):
    pass


class PatientRegisterRequest(BaseSchema):
    """Walk-in first-time patient registration (NEW in v2.1)."""
    name: str
    age: int
    gender: str
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    referring_doctor: Optional[str] = None
    referring_hospital: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_policy_number: Optional[str] = None
    chief_complaint: str
    encounter_type: str = "outpatient_consultation"
    admitting_doctor: Optional[str] = "Dr. K. S. Sharma"


class PatientUpdate(BaseSchema):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    blood_group: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    referring_doctor: Optional[str] = None
    referring_hospital: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_policy_number: Optional[str] = None


class PatientResponse(PatientBase):
    id: int
    created_at: datetime
    updated_at: datetime
    encounter_count: Optional[int] = 0
    last_visit_date: Optional[date] = None


# ----------------------------------------------------
# Physical Examination Schemas (NEW in v2.1)
# ----------------------------------------------------

class ExaminationFindingsBase(BaseSchema):
    bp_systolic: Optional[int] = None
    bp_diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    spo2: Optional[float] = None
    respiratory_rate: Optional[int] = None
    temperature: Optional[float] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    heart_sounds: Optional[str] = None
    murmurs: Optional[str] = None
    jvp: Optional[str] = None
    pedal_edema: Optional[str] = None
    breath_sounds: Optional[str] = None
    added_sounds: Optional[str] = None
    pallor: bool = False
    cyanosis: bool = False
    clubbing: bool = False
    lymphadenopathy: bool = False
    additional_findings: Optional[str] = None


class ExaminationFindingsCreate(ExaminationFindingsBase):
    pass


class ExaminationFindingsResponse(ExaminationFindingsBase):
    id: int
    encounter_id: int
    bmi: Optional[float] = None
    created_at: datetime
    updated_at: datetime


# ----------------------------------------------------
# Encounter Schemas
# ----------------------------------------------------

class EncounterBase(BaseSchema):
    admission_date: date
    discharge_date: Optional[date] = None
    status: str = "active"
    encounter_type: str = "inpatient"  # inpatient | outpatient_consultation | follow_up
    primary_diagnosis: Optional[str] = None
    secondary_diagnoses: Optional[list[str]] = None
    admitting_doctor: Optional[str] = None
    department: str = "Cardiology"
    notes: Optional[str] = None


class EncounterCreate(BaseSchema):
    patient_mrn: str
    admission_date: date
    discharge_date: Optional[date] = None
    encounter_type: str = "inpatient"
    primary_diagnosis: Optional[str] = None
    secondary_diagnoses: Optional[list[str]] = None
    admitting_doctor: Optional[str] = None
    department: str = "Cardiology"
    notes: Optional[str] = None


class EncounterUpdate(BaseSchema):
    discharge_date: Optional[date] = None
    status: Optional[str] = None
    encounter_type: Optional[str] = None
    primary_diagnosis: Optional[str] = None
    secondary_diagnoses: Optional[list[str]] = None
    admitting_doctor: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None


class EncounterResponse(EncounterBase):
    id: int
    patient_id: int
    created_at: datetime
    updated_at: datetime


class EncounterDetailResponse(EncounterResponse):
    patient: Optional[PatientResponse] = None
    document_count: int = 0
    summary_status: Optional[str] = None
    discharge_summary_id: Optional[int] = None
    medication_count: int = 0
    examination_findings: Optional[ExaminationFindingsResponse] = None


class PatientRegisterResponse(BaseSchema):
    patient: PatientResponse
    encounter: EncounterResponse


# ----------------------------------------------------
# Document Schemas
# ----------------------------------------------------

class DocumentResponse(BaseSchema):
    id: int
    encounter_id: int
    file_name: str
    file_path: str
    file_type: str
    file_size_bytes: int
    page_count: Optional[int] = None
    document_type: Optional[str] = None
    source_hospital: Optional[str] = None
    source_hospital_name: Optional[str] = None
    source_hospital_city: Optional[str] = None
    source_hospital_type: Optional[str] = None
    hospital_detection_method: Optional[str] = None
    hospital_detection_confidence: Optional[float] = 1.0
    document_date: Optional[date] = None
    is_external: bool = False
    ocr_confidence: Optional[float] = None
    extraction_status: str
    extraction_error: Optional[str] = None
    extraction_method: Optional[str] = None
    extracted_char_count: Optional[int] = 0
    raw_text: Optional[str] = None
    created_at: datetime


class DocumentUploadResponse(BaseSchema):
    id: int
    file_name: str
    file_type: Optional[str] = None
    file_size_bytes: Optional[int] = 0
    page_count: Optional[int] = None
    ocr_confidence: Optional[float] = None
    is_external: bool = False
    source_hospital: Optional[str] = None
    source_hospital_name: Optional[str] = None
    source_hospital_city: Optional[str] = None
    source_hospital_type: Optional[str] = None
    hospital_detection_method: Optional[str] = None
    hospital_detection_confidence: Optional[float] = 1.0
    document_date: Optional[date] = None
    extraction_status: str
    extraction_method: Optional[str] = None
    extracted_char_count: int = 0
    raw_text: Optional[str] = None
    extracted_data_count: int = 0
    extraction_warnings_count: int = 0
    extraction_warnings: list[str] = []
    message: str


class DocumentDetailResponse(DocumentResponse):
    raw_text: Optional[str] = None
    structured_tables: Optional[list[Any]] = None
    extraction_attempts: Optional[list[Any]] = None
    extracted_data_count: int = 0


class SetHospitalRequest(BaseSchema):
    hospital_name: str
    hospital_city: Optional[str] = None
    hospital_type: Optional[str] = "corporate_chain"
    is_external: bool = True


class AcceptExtractionItem(BaseSchema):
    id: int
    action: str  # accept | reject | modify
    new_value: Optional[dict[str, Any]] = None
    rejection_reason: Optional[str] = None


class AcceptExtractionRequest(BaseSchema):
    accepted_items: list[int] = []
    rejected_items: list[int] = []
    modified_items: list[dict[str, Any]] = []


class AcceptExtractionResponse(BaseSchema):
    document_id: int
    accepted_count: int
    rejected_count: int
    modified_count: int
    pending_count: int
    message: str


class CategoryCompletenessSource(BaseSchema):
    hospital: str
    is_external: bool
    document_count: int


class CategoryCompletenessItem(BaseSchema):
    name: str  # card key e.g. "key_imaging", "medications"
    title: str
    priority: str  # critical | high | medium | standard
    format: str = "text"
    status: str  # found | partial | missing
    sources: list[CategoryCompletenessSource] = []
    data_point_count: int = 0


class CategoryCompletenessResponse(BaseSchema):
    encounter_id: int
    categories: list[CategoryCompletenessItem]
    ready_to_generate: bool


class PatientHospitalItem(BaseSchema):
    hospital_name: str
    hospital_city: Optional[str] = None
    hospital_type: str = "corporate_chain"
    is_external: bool = False
    document_count: int = 0
    date_range: dict[str, Optional[str]] = Field(default_factory=dict)


class SystemConfigResponse(BaseSchema):
    environment: str = "local"
    llm_provider: str = "anthropic"
    storage: str = "local"
    home_hospital_name: str = "Apollo Hospitals"
    home_hospital_city: str = "Chennai"


class SystemConfigUpdate(BaseSchema):
    home_hospital_name: Optional[str] = None
    home_hospital_city: Optional[str] = None


class DocumentDiagnosticResponse(BaseSchema):
    document_id: int
    file_name: str
    file_type: str
    file_size_bytes: int
    extraction_method: Optional[str] = None
    extracted_char_count: int = 0
    extraction_attempts: Optional[list[Any]] = []
    raw_text_length: int = 0
    raw_text_preview: str = ""
    structured_tables_count: int = 0
    pii_stripped_length: int = 0
    pii_strip_ratio: float = 0.0
    pii_items_stripped: list[str] = []
    document_type_classified: Optional[str] = None
    classification_confidence: float = 0.0
    extraction_prompt_used: Optional[str] = None
    extracted_data_count: int = 0
    extracted_data_types: list[str] = []
    extraction_warnings: list[str] = []
    llm_input_text_length: int = 0
    llm_input_preview: str = ""
    llm_response_length: int = 0
    llm_model_used: Optional[str] = None
    processing_time_seconds: float = 0.0


class PipelineDocumentStatus(BaseSchema):
    id: int
    file_name: str
    extraction_status: str
    extraction_method: Optional[str] = None
    extracted_char_count: int = 0
    data_points: int = 0
    warnings_count: int = 0


class PipelineStatusResponse(BaseSchema):
    encounter_id: int
    documents: list[PipelineDocumentStatus] = []
    total_extracted_data_points: int = 0
    summary_generation_possible: bool = True
    blockers: list[str] = []


# ----------------------------------------------------
# Lab Result Item & Lab Summary Schemas
# ----------------------------------------------------

class LabResultItem(BaseSchema):
    test_name: str
    standardized_name: str
    category: str = "Other"
    value: Union[float, str]
    value_numeric: Optional[float] = None
    unit: str = ""
    standardized_unit: str = ""
    reference_range_text: Optional[str] = None
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    is_abnormal: bool = False
    abnormality_direction: Optional[str] = None  # high | low | normal | critical_high | critical_low
    flag_as_printed: Optional[str] = None
    clinical_significance: str = "normal"  # normal | borderline | abnormal | critical
    confidence: float = 1.0
    source_document_id: Optional[int] = None

class LabSummaryResponse(BaseSchema):
    encounter_id: int
    categories: Dict[str, List[LabResultItem]] = Field(default_factory=dict)
    trends: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    missing_expected_tests: List[str] = Field(default_factory=list)
    extraction_warnings_count: int = 0
    extraction_warnings: List[str] = Field(default_factory=list)


LabResultItem.model_rebuild()
LabSummaryResponse.model_rebuild()



# ----------------------------------------------------
# Extracted Data Schemas
# ----------------------------------------------------

class ExtractedDataResponse(BaseSchema):
    id: int
    document_id: int
    data_type: str
    data: dict[str, Any]
    confidence: float
    verified_by_doctor: bool
    verified_at: Optional[datetime] = None
    original_text_snippet: Optional[str] = None
    page_number: Optional[int] = None
    extraction_warnings: Optional[list[str]] = None
    target_category: Optional[str] = None
    acceptance_status: str = "pending"
    accepted_at: Optional[datetime] = None
    accepted_by: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime


class CorrectionRequest(BaseSchema):
    field_path: str
    old_value: Any
    new_value: Any
    reason: Optional[str] = None


# ----------------------------------------------------
# Medication Schemas
# ----------------------------------------------------

class MedicationBase(BaseSchema):
    drug_name: str
    generic_name: Optional[str] = None
    dose: str
    frequency: str
    route: str
    status: str
    reason_for_change: Optional[str] = None
    previous_dose: Optional[str] = None
    start_date: Optional[date] = None
    stop_date: Optional[date] = None


class MedicationCreate(MedicationBase):
    encounter_id: int
    source_document_id: Optional[int] = None


class MedicationUpdate(BaseSchema):
    drug_name: Optional[str] = None
    generic_name: Optional[str] = None
    dose: Optional[str] = None
    frequency: Optional[str] = None
    route: Optional[str] = None
    status: Optional[str] = None
    reason_for_change: Optional[str] = None
    previous_dose: Optional[str] = None
    verified_by_doctor: Optional[bool] = None


class MedicationResponse(MedicationBase):
    id: int
    encounter_id: int
    source_document_id: Optional[int] = None
    verified_by_doctor: bool
    created_at: datetime


class FieldChange(BaseSchema):
    field: str
    from_value: Optional[str] = Field(None, alias="from")
    to_value: Optional[str] = Field(None, alias="to")


class MedicationChangeDetail(BaseSchema):
    medication_id: int
    drug_name: str
    changes: list[FieldChange]


class MedicationDiff(BaseSchema):
    added: list[MedicationResponse] = []
    removed: list[MedicationResponse] = []
    modified: list[MedicationChangeDetail] = []
    unchanged: list[MedicationResponse] = []


class MedicalHistoryResponse(BaseSchema):
    """Aggregated longitudinal medical history profile (NEW in v2.1)."""
    patient_mrn: str
    comorbidities: list[str] = []
    past_procedures: list[dict[str, Any]] = []
    baseline_medications: list[MedicationResponse] = []
    external_documents_count: int = 0


# ----------------------------------------------------
# Timeline Schemas
# ----------------------------------------------------

class TimelineEventResponse(BaseSchema):
    id: int
    encounter_id: int
    event_datetime: datetime
    event_type: str
    title: str
    description: Optional[str] = None
    severity: Optional[str] = None
    source_document_id: Optional[int] = None
    created_at: datetime


# ----------------------------------------------------
# Discharge & Consultation Summary Schemas
# ----------------------------------------------------

class CriticalAlert(BaseSchema):
    id: str
    category: str  # "lab_critical" | "lab_delta" | "verify_flag" | "guideline_gap"
    label: str
    value: str
    severity: str  # "critical" | "warning" | "info"
    trend: Optional[str] = None  # "up" | "down" | "neutral" | "warning"
    section_key: Optional[str] = None


class EvidenceLinkResponse(BaseSchema):
    id: int
    section_id: int
    sentence_index: int
    source_document_id: Optional[int] = None
    page_number: Optional[int] = None
    source_text: str
    confidence: float


class SummarySectionResponse(BaseSchema):
    id: int
    summary_id: int
    section_key: str
    section_title: str
    content: str
    sort_order: int
    priority: str = "standard"  # critical | high | medium | standard
    section_format: str = "text"  # text | table | structured_form
    is_edited: bool = False
    edited_at: Optional[datetime] = None
    auto_promoted: bool = False
    original_content: Optional[str] = None
    flags: Optional[list[str]] = None
    evidence_links: list[EvidenceLinkResponse] = []


class DischargeSummaryResponse(BaseSchema):
    id: int
    encounter_id: int
    version: int
    status: str
    summary_type: str = "discharge"  # discharge | consultation
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    llm_model: Optional[str] = None
    llm_provider: Optional[str] = None
    generation_time_seconds: Optional[float] = None
    flags_count: int
    created_at: datetime
    updated_at: datetime


class DischargeSummaryDetailResponse(DischargeSummaryResponse):
    sections: list[SummarySectionResponse] = []
    critical_alerts: list[CriticalAlert] = []
    missing_expected_tests: list[str] = []


class GenerateSummaryRequest(BaseSchema):
    encounter_id: int
    document_ids: list[int] = []
    regenerate: bool = False


class GenerateSummaryResponse(BaseSchema):
    summary_id: int
    version: int
    status: str
    summary_type: str = "discharge"
    sections: list[SummarySectionResponse]
    critical_alerts: list[CriticalAlert] = []
    missing_expected_tests: list[str] = []
    flags_count: int
    generation_time_seconds: float


class VerifyFlagRequest(BaseSchema):
    flag_text: str
    resolution_note: Optional[str] = None


class VerifyFlagResponse(BaseSchema):
    section_key: str
    remaining_flags: list[str]
    priority: str
    auto_promoted: bool
    summary_flags_count: int
    content: str


class SectionUpdateRequest(BaseSchema):
    content: Optional[str] = None
    structured_data: Optional[Any] = None



# ----------------------------------------------------
# Audit Schemas
# ----------------------------------------------------

class AuditLogResponse(BaseSchema):
    id: int
    created_at: datetime
    actor: str
    action: str
    entity_type: str
    entity_id: int
    description: Optional[str] = None
    before_state: Optional[dict[str, Any]] = None
    after_state: Optional[dict[str, Any]] = None
    ip_address: Optional[str] = None
    extra_metadata: Optional[dict[str, Any]] = None
