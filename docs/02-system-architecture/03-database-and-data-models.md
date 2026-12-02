# Data Models Specification

> **Document Version:** 2.4
> **Status:** FINALIZED (v2.3 Lab Report Pipeline + v2.4 Pipeline Integrity & LLM Grounding)
> **ORM:** SQLAlchemy 2.0 (declarative)
> **Validation:** Pydantic v2
> **DB:** SQLite (local) → PostgreSQL (cloud)

---

## 1. Entity Relationship Diagram

```
Patient (1) ──────< (N) Encounter
                          │
                          ├──< (N) Document
                          │         │
                          │         └──< (N) ExtractedData (Enhanced Lab Schema + Warnings)
                          │
                          ├──< (N) Medication
                          │
                          ├──< (N) TimelineEvent
                          │
                          ├──< (1) ExaminationFindings
                          │
                          └──< (N) DischargeSummary (Discharge / Consultation)
                                    │ (missing_expected_tests)
                                    └──< (N) SummarySection
                                              │
                                              └──< (N) EvidenceLink

AuditLog (standalone — references any entity by type + id)
```

---

## 2. SQLAlchemy ORM Models

### 2.1 Base Model

```python
# All models inherit from this
class BaseModel(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())
    is_deleted: Mapped[bool] = mapped_column(default=False)  # Soft delete
```

### 2.2 Patient

```python
class Patient(BaseModel):
    __tablename__ = "patients"

    mrn: Mapped[str] = mapped_column(String(50), unique=True, index=True)  # Auto-generated: MRN-YYYY-NNNN
    name: Mapped[str] = mapped_column(String(200))
    age: Mapped[int]
    gender: Mapped[str] = mapped_column(String(20))  # Male / Female / Other
    date_of_birth: Mapped[Optional[date]]
    blood_group: Mapped[Optional[str]] = mapped_column(String(10))
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    address: Mapped[Optional[str]] = mapped_column(Text)
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(200))
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(20))

    # Referral and insurance metadata
    referring_doctor: Mapped[Optional[str]] = mapped_column(String(200))
    referring_hospital: Mapped[Optional[str]] = mapped_column(String(200))
    insurance_provider: Mapped[Optional[str]] = mapped_column(String(200))
    insurance_policy_number: Mapped[Optional[str]] = mapped_column(String(100))  # Text string, not financial account

    # Relationships
    encounters: Mapped[list["Encounter"]] = relationship(back_populates="patient")
```

### 2.3 Encounter

```python
class Encounter(BaseModel):
    __tablename__ = "encounters"

    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    admission_date: Mapped[date]
    discharge_date: Mapped[Optional[date]]
    status: Mapped[str] = mapped_column(String(20), default="active")
    # Status: active | discharged | summary_draft | summary_approved

    encounter_type: Mapped[str] = mapped_column(String(50), default="inpatient")
    # Types: inpatient | outpatient_consultation | follow_up

    primary_diagnosis: Mapped[Optional[str]] = mapped_column(String(500))
    secondary_diagnoses: Mapped[Optional[str]] = mapped_column(JSON)  # list[str]
    admitting_doctor: Mapped[Optional[str]] = mapped_column(String(200))
    department: Mapped[str] = mapped_column(String(100), default="Cardiology")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    patient: Mapped["Patient"] = relationship(back_populates="encounters")
    documents: Mapped[list["Document"]] = relationship(back_populates="encounter")
    medications: Mapped[list["Medication"]] = relationship(back_populates="encounter")
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(back_populates="encounter")
    discharge_summaries: Mapped[list["DischargeSummary"]] = relationship(back_populates="encounter")
    examination_findings: Mapped[Optional["ExaminationFindings"]] = relationship(back_populates="encounter", uselist=False)
```

### 2.4 Document

```python
class Document(BaseModel):
    __tablename__ = "documents"

    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    file_name: Mapped[str] = mapped_column(String(500))
    file_path: Mapped[str] = mapped_column(String(1000))  # Relative to data/documents/
    file_type: Mapped[str] = mapped_column(String(20))  # pdf | jpeg | png
    file_size_bytes: Mapped[int]
    page_count: Mapped[Optional[int]]
    document_type: Mapped[Optional[str]] = mapped_column(String(50))
    # Document type (AI-classified): discharge_summary | echo_report | cath_report |
    #   lab_report | prescription | progress_note | operative_note | referral_letter | imaging_report | ecg_report

    source_hospital: Mapped[Optional[str]] = mapped_column(String(200))
    document_date: Mapped[Optional[date]]
    is_external: Mapped[bool] = mapped_column(default=False)

    # NEW in v2.5: Automated Hospital Source Detection fields
    source_hospital_name: Mapped[Optional[str]] = mapped_column(String(200))
    source_hospital_city: Mapped[Optional[str]] = mapped_column(String(100))
    source_hospital_type: Mapped[Optional[str]] = mapped_column(String(50))  # corporate_chain | medical_college | government | private_clinic | diagnostic_center
    hospital_detection_method: Mapped[Optional[str]] = mapped_column(String(50))  # regex_header | manual | default_home
    hospital_detection_confidence: Mapped[Optional[float]] = mapped_column(Float, default=1.0)

    raw_text: Mapped[Optional[str]] = mapped_column(Text)  # Full extracted text
    ocr_confidence: Mapped[Optional[float]]  # 0.0 to 1.0 for scanned docs
    extraction_status: Mapped[str] = mapped_column(String(20), default="pending")
    # Status: pending | processing | completed | failed | low_quality
    extraction_error: Mapped[Optional[str]] = mapped_column(Text)

    # Structured tables and extraction audit fields
    structured_tables: Mapped[Optional[list]] = mapped_column(JSON)  # Table matrices extracted by pdfplumber
    extraction_method: Mapped[Optional[str]] = mapped_column(String(50))  # pymupdf | pdfplumber | tesseract_ocr | pymupdf+pdfplumber
    extracted_char_count: Mapped[Optional[int]] = mapped_column(Integer, default=0)
    extraction_attempts: Mapped[Optional[list]] = mapped_column(JSON)  # Array of attempt logs with method, char count, confidence

    # Relationships
    encounter: Mapped["Encounter"] = relationship(back_populates="documents")
    extracted_data: Mapped[list["ExtractedData"]] = relationship(back_populates="document")
```

### 2.5 ExtractedData

```python
class ExtractedData(BaseModel):
    __tablename__ = "extracted_data"

    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    data_type: Mapped[str] = mapped_column(String(50), index=True)
    # Types: diagnosis | procedure | medication | lab_result | vital_sign |
    #        echo_finding | cath_finding | hospital_course_event | follow_up | imaging_finding | ecg_finding
    data: Mapped[dict] = mapped_column(JSON)  # Structured extraction per type
    confidence: Mapped[float]  # 0.0 to 1.0
    verified_by_doctor: Mapped[bool] = mapped_column(default=False)
    verified_at: Mapped[Optional[datetime]]
    original_text_snippet: Mapped[Optional[str]] = mapped_column(Text)  # Source text from document
    page_number: Mapped[Optional[int]]

    # NEW in v2.3 / v2.4: Deterministic validation warnings
    extraction_warnings: Mapped[Optional[list]] = mapped_column(JSON)  # Array of sanity check and range warnings

    # NEW in v2.5: Category Mapping & Doctor Confirmation Gate
    target_category: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    # Target summary card: key_imaging | lab_summary | critical_labs | procedures |
    #                      medications | primary_diagnosis | secondary_diagnoses |
    #                      comorbidities | hospital_course | follow_up_plan | condition
    acceptance_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    # Status: pending | accepted | rejected | modified
    accepted_at: Mapped[Optional[datetime]]
    accepted_by: Mapped[Optional[str]] = mapped_column(String(200))
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    document: Mapped["Document"] = relationship(back_populates="extracted_data")
```

### 2.6 ExaminationFindings (NEW in v2.1)

```python
class ExaminationFindings(BaseModel):
    __tablename__ = "examination_findings"

    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), unique=True, index=True)

    # Vitals
    bp_systolic: Mapped[Optional[int]]  # mm Hg
    bp_diastolic: Mapped[Optional[int]]  # mm Hg
    heart_rate: Mapped[Optional[int]]  # bpm
    spo2: Mapped[Optional[float]]  # %
    respiratory_rate: Mapped[Optional[int]]  # breaths/min
    temperature: Mapped[Optional[float]]  # °F or °C
    weight_kg: Mapped[Optional[float]]
    height_cm: Mapped[Optional[float]]
    bmi: Mapped[Optional[float]]  # auto-calculated: weight / (height/100)^2

    # Cardiovascular Examination
    heart_sounds: Mapped[Optional[str]] = mapped_column(String(100))  # e.g., "S1 S2 heard", "S3 gallop present"
    murmurs: Mapped[Optional[str]] = mapped_column(String(200))  # e.g., "Grade 3/6 Pan-systolic murmur at apex"
    jvp: Mapped[Optional[str]] = mapped_column(String(100))  # e.g., "Elevated 4cm above sternal angle", "Normal"
    pedal_edema: Mapped[Optional[str]] = mapped_column(String(100))  # e.g., "Bilateral pitting +2", "Absent"

    # Respiratory Examination
    breath_sounds: Mapped[Optional[str]] = mapped_column(String(100))  # e.g., "Bilateral vesicular", "Decreased at bases"
    added_sounds: Mapped[Optional[str]] = mapped_column(String(200))  # e.g., "Bilateral basal crepitations", "Wheeze"

    # General Physical Examination
    pallor: Mapped[bool] = mapped_column(default=False)
    cyanosis: Mapped[bool] = mapped_column(default=False)
    clubbing: Mapped[bool] = mapped_column(default=False)
    lymphadenopathy: Mapped[bool] = mapped_column(default=False)

    # Free-text Additional Findings
    additional_findings: Mapped[Optional[str]] = mapped_column(Text)

    # Relationship
    encounter: Mapped["Encounter"] = relationship(back_populates="examination_findings")
```

### 2.7 Medication

```python
class Medication(BaseModel):
    __tablename__ = "medications"

    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    drug_name: Mapped[str] = mapped_column(String(200))
    generic_name: Mapped[Optional[str]] = mapped_column(String(200))  # Resolved from Indian brand names
    dose: Mapped[str] = mapped_column(String(100))  # "75mg", "5mg/5ml"
    frequency: Mapped[str] = mapped_column(String(100))  # "OD", "BD", "TID", "QID", "SOS"
    route: Mapped[str] = mapped_column(String(50))  # Oral, IV, SC, IM, Topical, Inhaled
    status: Mapped[str] = mapped_column(String(20))
    # Status: continued | new | stopped | modified
    reason_for_change: Mapped[Optional[str]] = mapped_column(Text)
    previous_dose: Mapped[Optional[str]] = mapped_column(String(100))  # If modified
    start_date: Mapped[Optional[date]]
    stop_date: Mapped[Optional[date]]
    source_document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("documents.id"))
    verified_by_doctor: Mapped[bool] = mapped_column(default=False)

    # Relationships
    encounter: Mapped["Encounter"] = relationship(back_populates="medications")
```

### 2.8 TimelineEvent

```python
class TimelineEvent(BaseModel):
    __tablename__ = "timeline_events"

    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    event_datetime: Mapped[datetime] = mapped_column(index=True)
    event_type: Mapped[str] = mapped_column(String(50))
    # Types: admission | procedure | lab | medication_change | imaging |
    #        consultation | vital_alert | complication | discharge | external_event
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text)
    severity: Mapped[Optional[str]] = mapped_column(String(20))  # info | warning | critical
    source_document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("documents.id"))

    # Relationships
    encounter: Mapped["Encounter"] = relationship(back_populates="timeline_events")
```

### 2.9 DischargeSummary / ConsultationSummary

```python
class DischargeSummary(BaseModel):
    __tablename__ = "discharge_summaries"

    encounter_id: Mapped[int] = mapped_column(ForeignKey("encounters.id"), index=True)
    version: Mapped[int] = mapped_column(default=1)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    # Status: draft | reviewed | approved

    # NEW in v2.1: Summary classification
    summary_type: Mapped[str] = mapped_column(String(50), default="discharge")
    # Types: discharge | consultation

    approved_by: Mapped[Optional[str]] = mapped_column(String(200))
    approved_at: Mapped[Optional[datetime]]
    llm_model: Mapped[Optional[str]] = mapped_column(String(100))
    llm_provider: Mapped[Optional[str]] = mapped_column(String(50))  # anthropic | gemini | ollama
    generation_time_seconds: Mapped[Optional[float]]
    flags_count: Mapped[int] = mapped_column(default=0)  # Number of unresolved [VERIFY] items

    # Relationships
    encounter: Mapped["Encounter"] = relationship(back_populates="discharge_summaries")
    sections: Mapped[list["SummarySection"]] = relationship(back_populates="summary", cascade="all, delete-orphan")
```

### 2.10 SummarySection

```python
class SummarySection(BaseModel):
    __tablename__ = "summary_sections"

    summary_id: Mapped[int] = mapped_column(ForeignKey("discharge_summaries.id"), index=True)
    section_key: Mapped[str] = mapped_column(String(50))
    # Discharge keys: primary_diagnosis | secondary_diagnoses | presenting_complaint |
    #                 hospital_course | procedures | investigations_labs | investigations_imaging |
    #                 medications_at_discharge | condition_at_discharge | follow_up_plan |
    #                 warning_signs | patient_education
    # Consultation keys: patient_demographics | referral_details | presenting_complaint |
    #                 relevant_history | examination_findings | clinical_assessment |
    #                 management_plan | medications_prescribed | follow_up_advice | referral_back
    section_title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)  # Markdown or serialized JSON table/form content
    sort_order: Mapped[int]
    
    # NEW in v2.2 — Priority Cards & Edit Mode fields
    priority: Mapped[str] = mapped_column(String(20), default="standard")  # critical | high | medium | standard
    section_format: Mapped[str] = mapped_column(String(30), default="text")  # text | table | structured_form
    is_edited: Mapped[bool] = mapped_column(default=False)
    edited_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    auto_promoted: Mapped[bool] = mapped_column(Boolean, default=False)  # True when [VERIFY] flag promotes card to CRITICAL
    
    original_content: Mapped[Optional[str]] = mapped_column(Text)
    flags: Mapped[Optional[list]] = mapped_column(JSON)

    # Relationships
    summary: Mapped["DischargeSummary"] = relationship(back_populates="sections")
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(back_populates="section", cascade="all, delete-orphan")
```

### 2.11 EvidenceLink

```python
class EvidenceLink(BaseModel):
    __tablename__ = "evidence_links"

    section_id: Mapped[int] = mapped_column(ForeignKey("summary_sections.id"), index=True)
    sentence_index: Mapped[int]
    source_document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("documents.id"))
    page_number: Mapped[Optional[int]]
    source_text: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float]  # 0.0 to 1.0

    # Relationships
    section: Mapped["SummarySection"] = relationship(back_populates="evidence_links")
```

### 2.12 AuditLog

```python
class AuditLog(BaseModel):
    __tablename__ = "audit_logs"

    is_deleted = None  # Immutable

    actor: Mapped[str] = mapped_column(String(200))  # "Dr. [Name]" or "SYSTEM"
    action: Mapped[str] = mapped_column(String(50), index=True)
    # Actions: create | update | delete | generate | approve | reject |
    #          upload | extract | verify | register | export
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    # Types: patient | encounter | document | examination_findings | medication | discharge_summary
    entity_id: Mapped[int]
    description: Mapped[Optional[str]] = mapped_column(Text)
    before_state: Mapped[Optional[dict]] = mapped_column(JSON)
    after_state: Mapped[Optional[dict]] = mapped_column(JSON)
    ip_address: Mapped[Optional[str]] = mapped_column(String(50))
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON)
```

---

## 3. Pydantic Schemas (API Layer)

### 3.1 Patient Registration Schemas (NEW in v2.1)

```python
class PatientRegisterRequest(BaseModel):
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
    encounter_type: str = "outpatient_consultation"  # outpatient_consultation | inpatient
    admitting_doctor: Optional[str] = "Dr. K. S. Sharma"

class PatientRegisterResponse(BaseModel):
    patient: PatientResponse
    encounter: EncounterResponse
```

### 3.2 Physical Examination Schemas (NEW in v2.1)

```python
class ExaminationFindingsCreate(BaseModel):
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

class ExaminationFindingsResponse(ExaminationFindingsCreate):
    id: int
    encounter_id: int
    bmi: Optional[float] = None
    created_at: datetime
```

### 3.3 Aggregated Medical History Schema (NEW in v2.1)

```python
class MedicalHistoryResponse(BaseModel):
    patient_mrn: str
    comorbidities: list[str]
    past_procedures: list[dict]  # [{"procedure": "PCI to LAD", "date": "2024-04-12", "hospital": "Apollo Chennai"}]
    baseline_medications: list[MedicationResponse]
    external_documents_count: int
```

### 3.4 Critical Alert & Priority Summary Schemas (NEW in v2.2 — Priority Cards)

```python
class CriticalAlert(BaseModel):
    """Auto-derived critical data points for the sticky alerts bar (NEW in v2.2)."""
    type: str  # lab_critical | lab_delta | verify_flag | guideline_gap
    label: str  # "Troponin I Peak", "Creatinine Delta", "Unresolved Flags", "Missing DAPT"
    value: str  # "3.4 ng/mL (>2x URL)", "+0.4 mg/dL", "2 flags", "Aspirin missing"
    trend: Optional[str] = None  # "↑" | "↘" | "↓" | None
    severity: str  # "critical" (red) | "warning" (amber)
    source_document_id: Optional[int] = None

class SummarySectionResponse(BaseModel):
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

class DischargeSummaryDetailResponse(BaseModel):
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
    critical_alerts: list[CriticalAlert] = []  # Auto-computed server-side from extracted clinical data
    missing_expected_tests: list[str] = []  # NEW in v2.3: missing cardiac panels
    sections: list[SummarySectionResponse] = []
    created_at: datetime
    updated_at: datetime
```

### 3.5 Enhanced Lab Result Extraction Schema (NEW in v2.3 / v2.4)

```python
class LabResultItem(BaseModel):
    test_name: str  # Exact printed test name
    standardized_name: str  # Normalized name from TEST_NAME_MAP
    category: str  # CBC, LFT, RFT, Lipid, Thyroid, Cardiac, Coagulation, Urine, Diabetes, Iron, Electrolytes, Other
    value: Union[float, str]
    value_numeric: Optional[float] = None
    unit: str
    standardized_unit: str
    reference_range_text: Optional[str] = None
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    is_abnormal: bool = False
    abnormality_direction: Optional[Literal["high", "low", "normal", "critical_high", "critical_low"]] = None
    flag_as_printed: Optional[str] = None  # "H", "L", "*", etc.
    clinical_significance: Literal["normal", "borderline", "abnormal", "critical"] = "normal"
    confidence: float = 1.0

class LabReportExtractionData(BaseModel):
    report_metadata: dict  # lab_name, report_date, patient_name_on_report, sample_type, etc.
    test_count: int
    abnormal_count: int
    critical_count: int
    categories_found: list[str]
    overall_confidence: float
    results: list[LabResultItem]
```

---

## 4. Indian Medical Data Handling

*(Includes existing mappings for `INDIAN_BRAND_MAP`, `INDIAN_DATE_FORMATS`, and `MEDICAL_ABBREVIATIONS`)*

---

## 5. NEW in v2.3 — Lab Reference Configuration (`app/config/lab_reference.py`)

### 5.1 Standard Test Name Mapping (`TEST_NAME_MAP`)
Maps regional, brand, and typographical variants of Indian lab tests to standardized names (e.g., `Haemoglobin` / `Hb` $\rightarrow$ `Hemoglobin`, `S. Creatinine` $\rightarrow$ `Creatinine`, `Total Leucocyte Count` $\rightarrow$ `WBC`, `SGOT` $\rightarrow$ `AST`, `SGPT` $\rightarrow$ `ALT`, `TLC` $\rightarrow$ `WBC`, `GRBS` $\rightarrow$ `Random Glucose`).

### 5.2 Standard Unit Normalization (`UNIT_NORMALIZATION`)
Normalizes variant units (e.g., `gm/dL` / `gm%` $\rightarrow$ `g/dL`, `lakhs/cumm` $\rightarrow$ `x10⁵/µL`, `cells/cumm` $\rightarrow$ `cells/µL`, `mg/dl` $\rightarrow$ `mg/dL`, `umol/L` $\rightarrow$ `µmol/L`, `uIU/mL` $\rightarrow$ `µIU/mL`).

### 5.3 Fallback Reference Ranges (`STANDARD_REFERENCE_RANGES`)
Default reference intervals applied only when a report omits reference bounds, supporting gender stratification (e.g., Hemoglobin Male $13.0 - 17.0\,\text{g/dL}$, Female $12.0 - 15.0\,\text{g/dL}$; Fasting Glucose $70 - 100\,\text{mg/dL}$; Potassium $3.5 - 5.0\,\text{mEq/L}$).

### 5.4 Cardiology Expected Panels (`CARDIOLOGY_EXPECTED_PANELS`)
Standard panel checklist used by Node 3.5 to determine `missing_expected_tests`:
- **Cardiac Markers:** `Troponin I`, `Troponin T`, `hs-Troponin`, `CK-MB`, `BNP`, `NT-proBNP`
- **Renal Function:** `Creatinine`, `BUN`
- **Electrolytes:** `Sodium`, `Potassium`, `Magnesium`, `Chloride`
- **CBC:** `Hemoglobin`, `WBC`, `Platelets`
- **Coagulation:** `PT`, `INR`, `aPTT`
- **Metabolic & Lipid:** `Fasting Glucose`, `HbA1c`, `Total Cholesterol`, `LDL`, `HDL`, `Triglycerides`
- **Liver & Thyroid:** `AST`, `ALT`, `TSH`

---

## 6. System Configuration Model (`SystemSetting`)

```python
class SystemSetting(BaseModel):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[str] = mapped_column(Text)
    description: Mapped[Optional[str]] = mapped_column(String(255))
```

---

## 7. NEW in v2.5 — Category Mapping Configuration (`app/config/data_category_mapping.py`)

### 7.1 Category Mapping Registry (`DOCUMENT_DATA_TYPE_CATEGORY_MAP`)

| Document Type | Extracted Data Type | Maps To Category/Card | Priority | Format |
|---|---|---|---|---|
| `lab_report` | `lab_result` | `lab_summary` (+ `critical_labs` if abnormal) | 🟡 MEDIUM / 🔴 CRITICAL | table |
| `echo_report` | `echo_finding` | `key_imaging` | 🟠 HIGH | structured_form |
| `echo_report` | `vital_sign` | `condition` / timeline | 🟢 STANDARD | text |
| `cath_report` | `cath_finding` | `key_imaging` | 🟠 HIGH | structured_form |
| `cath_report` | `procedure` | `procedures` | 🟠 HIGH | text |
| `discharge_summary` | `diagnosis` | `primary_diagnosis` / `secondary_diagnoses` | 🔴 CRITICAL | text |
| `discharge_summary` | `procedure` | `procedures` | 🟠 HIGH | text |
| `discharge_summary` | `medication` | `medications` | 🔴 CRITICAL | table |
| `discharge_summary` | `lab_result` | `lab_summary` | 🟡 MEDIUM | table |
| `discharge_summary` | `vital_sign` | `condition` | 🟢 STANDARD | text |
| `discharge_summary` | `hospital_course_event` | `hospital_course` | 🟡 MEDIUM | text |
| `discharge_summary` | `follow_up` | `follow_up_plan` | 🟢 STANDARD | text |
| `discharge_summary` | `echo_finding` | `key_imaging` | 🟠 HIGH | structured_form |
| `discharge_summary` | `cath_finding` | `key_imaging` | 🟠 HIGH | structured_form |
| `prescription` | `medication` | `medications` | 🔴 CRITICAL | table |
| `progress_note` | `vital_sign` | `condition` | 🟢 STANDARD | text |
| `progress_note` | `medication` | `medications` | 🔴 CRITICAL | table |
| `progress_note` | `hospital_course_event` | `hospital_course` | 🟡 MEDIUM | text |
| `progress_note` | `lab_result` | `lab_summary` | 🟡 MEDIUM | table |
| `operative_note` | `procedure` | `procedures` | 🟠 HIGH | text |
| `operative_note` | `diagnosis` | `primary_diagnosis` / `secondary_diagnoses` | 🔴 CRITICAL | text |
| `operative_note` | `medication` | `medications` | 🔴 CRITICAL | table |
| `referral_letter` | `diagnosis` | `comorbidities` | 🟠 HIGH | text |
| `referral_letter` | `medication` | `medications` | 🔴 CRITICAL | table |
| `referral_letter` | `follow_up` | `follow_up_plan` | 🟢 STANDARD | text |
| `imaging_report` | `imaging_finding` | `key_imaging` | 🟠 HIGH | structured_form |
| `ecg_report` | `ecg_finding` | `key_imaging` | 🟠 HIGH | structured_form |

### 7.2 Doctor Confirmation Gate Schemas

```python
class AcceptExtractionItem(BaseModel):
    id: int
    action: Literal["accept", "reject", "modify"]
    new_value: Optional[dict] = None
    rejection_reason: Optional[str] = None

class AcceptExtractionRequest(BaseModel):
    accepted_items: list[int] = []
    rejected_items: list[int] = []
    modified_items: list[dict] = []  # [{"id": 1, "new_value": {...}}]

class CategoryCompletenessSource(BaseModel):
    hospital: str
    is_external: bool
    document_count: int

class CategoryCompletenessItem(BaseModel):
    name: str  # card key e.g. "key_imaging", "medications"
    title: str
    priority: str  # critical | high | medium | standard
    status: Literal["found", "partial", "missing"]
    sources: list[CategoryCompletenessSource] = []
    data_point_count: int = 0

class CategoryCompletenessResponse(BaseModel):
    encounter_id: int
    categories: list[CategoryCompletenessItem]
    ready_to_generate: bool
```


---

## 8. Clinical Document Intelligence & Factuality Verification Models (v3.1)

Alembic revision `5a9b3c4d5e6f`.

| Model | Purpose |
|---|---|
| `DocumentPage` | Per-page text, OCR confidence, tables, category |
| `ProcessingJob` | Pipeline stage status and retries per document |
| `EvidenceSpan` | Page/offset/bbox pointer to the original text |
| `ClinicalFact` | Extracted A–W fact; original value immutable |
| `PhysicianReview` | Versioned physician decision/correction (Layer 4) |
| `ClinicalReportSummary` | Generated scope summary with source fact ids |
| `SummaryClaim` | Atomic claim extracted from a generated summary |
| `ClaimEvidence` | Evidence retrieved independently for a claim |
| `VerificationResult` | Multi-tier verdict, reasoning, temporal analysis |
| `GoldStandardAnnotation` | Expert/perturbation ground truth |
| `Experiment`, `ExperimentResult` | Reproducible verifier benchmark runs |

## 9. HIS Workspace, IPD/OPD & Provenance Models (v3.2)

Alembic revision `6b1c2d3e4f5a`.

| Model | Purpose |
|---|---|
| `Organization`, `Department` | Tenant and clinical units |
| `HealthcareProfessional` | Clinician identity, role, scope flags |
| `PhysicianSession` | Server-side bearer session |
| `CareTeamAssignment` | Encounter-level access grant |
| `InpatientAdmission`, `OutpatientConsultation` | IPD/OPD sub-records of `Encounter` |
| `ClinicalNoteEntry` | Manual note with versioned amendments |
| `DatasetImportRecord` | Import audit: checksum, mappings, errors |

`Patient` gains provenance (`data_source`, `external_source_id`, `external_dataset_name`) and background fields; `Encounter` gains `clinical_status_code`, `referring_encounter_id`, `reason_for_visit`, `chief_complaint`.

**Immutability invariants**
1. Raw documents and evidence spans are never modified after ingestion.
2. Extracted `ClinicalFact` originals are never overwritten; corrections are new `PhysicianReview` rows.
3. A finalized `ClinicalNoteEntry` is never edited; an amendment marks it `AMENDED` and inserts `version + 1` with `parent_note_id` and a mandatory reason.
