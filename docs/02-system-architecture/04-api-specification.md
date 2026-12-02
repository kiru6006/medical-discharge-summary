# API Specification

> **Document Version:** 2.5
> **Status:** FINALIZED (v2.4 Integrity & Grounding + v2.5 Category Mapping, Hospital Detection & Doctor Confirmation Gate)
> **Base URL:** `http://localhost:8000/api/v1`
> **Format:** JSON
> **Auth:** PIN-based (local), JWT (cloud)

---

## 1. API Design Rules

- All responses wrapped in `{ "data": ..., "meta": {...} }` for lists, raw object for single entities
- All list endpoints support `?page=1&page_size=20`
- Soft delete: `DELETE` sets `is_deleted=true`, never removes rows
- Every mutating operation creates an AuditLog entry automatically (via service layer, not route)
- Timestamps in ISO 8601: `2026-09-08T14:30:00Z`
- Error format: `{ "error": { "code": "EXTRACTION_FAILED", "message": "...", "details": {...} } }`

---

## 2. Health & System Configuration

```
GET /health
  Response: { "status": "ok", "version": "2.5.0", "db": "connected", "llm": "available" | "unavailable" }

GET /system/config [UPDATED in v2.5]
  Response: {
    "environment": "local",
    "llm_provider": "anthropic" | "gemini",
    "storage": "local",
    "home_hospital_name": "Apollo Hospitals",
    "home_hospital_city": "Chennai"
  }

PATCH /system/config [NEW in v2.5]
  Body: {
    "home_hospital_name"?: str,
    "home_hospital_city"?: str
  }
  Response: SystemConfigResponse
  Audit: UPDATE system_config
```

---

## 3. Patients & Registration (UC: Patient Management, UC-10)

```
GET /patients
  Query: ?search=<name_or_mrn>&page=1&page_size=20
  Response: PaginatedResponse<PatientResponse>
  Notes: Fuzzy search on name, exact match on MRN

GET /patients/:mrn
  Response: PatientResponse (with encounter count, last visit date, referral details, insurance info)

POST /patients
  Body: PatientCreate { mrn, name, age, gender, date_of_birth?, blood_group?, phone?, email?, address?, emergency_contact_name?, emergency_contact_phone?, referring_doctor?, referring_hospital?, insurance_provider?, insurance_policy_number? }
  Response: PatientResponse
  Audit: CREATE patient

POST /patients/register [NEW in v2.1]
  Body: PatientRegisterRequest {
    name: str,
    age: int,
    gender: str,
    date_of_birth?: date,
    blood_group?: str,
    phone?: str,
    email?: str,
    address?: str,
    emergency_contact_name?: str,
    emergency_contact_phone?: str,
    referring_doctor?: str,
    referring_hospital?: str,
    insurance_provider?: str,
    insurance_policy_number?: str,
    chief_complaint?: str
  }
  Response: PatientRegisterResponse {
    patient: PatientResponse,
    encounter: EncounterResponse,
    message: "Patient registered successfully"
  }
  Behavior:
    1. Generates MRN in sequence format: MRN-YYYY-NNNN
    2. Creates Patient record
    3. Automatically creates first Encounter (encounter_type="outpatient_consultation", status="active", notes=chief_complaint)
  Audit: REGISTER patient + CREATE initial encounter

PATCH /patients/:mrn
  Body: PatientUpdate (partial)
  Response: PatientResponse
  Audit: UPDATE patient (before/after)

GET /patients/:mrn/encounters
  Query: ?status=active|discharged|summary_approved&encounter_type=inpatient|outpatient_consultation&page=1&page_size=20
  Response: PaginatedResponse<EncounterResponse>

GET /patients/:mrn/timeline
  Response: list[TimelineEventResponse] (across ALL encounters, chronological, with "External" badges for external events)
  Notes: Longitudinal view (UC-03)

GET /patients/:mrn/external-records [NEW in v2.1]
  Response: list[DocumentResponse] (all documents where is_external = true across encounters)
  Notes: UC-11 (External Records View)

GET /patients/:mrn/medical-history [NEW in v2.1]
  Response: MedicalHistoryResponse {
    patient_mrn: str,
    comorbidities: list[str],
    past_procedures: list[dict],
    baseline_medications: list[MedicationResponse],
    external_documents_count: int
  }
  Notes: Aggregated longitudinal profile synthesized from external and past records

GET /patients/:mrn/hospitals [NEW in v2.5]
  Response: list[{
    hospital_name: str,
    hospital_city: Optional[str],
    hospital_type: str,
    is_external: bool,
    document_count: int,
    date_range: { "first": Optional[str], "last": Optional[str] }
  }]
  Notes: Aggregates all hospital and clinic origins from which records were uploaded for this patient
```

---

## 4. Encounters & Physical Examination

```
GET /encounters/:id
  Response: EncounterDetailResponse (includes document count, summary status, medication count, examination_findings)

POST /encounters
  Body: EncounterCreate { patient_mrn, admission_date, encounter_type?, primary_diagnosis?, admitting_doctor?, notes? }
  Response: EncounterResponse
  Audit: CREATE encounter

PATCH /encounters/:id
  Body: EncounterUpdate (partial — discharge_date, status, primary_diagnosis, encounter_type, etc.)
  Response: EncounterResponse
  Audit: UPDATE encounter

POST /encounters/:id/examination [NEW in v2.1]
  Body: ExaminationFindingsCreate {
    bp_systolic?, bp_diastolic?, heart_rate?, spo2?, respiratory_rate?,
    temperature?, weight_kg?, height_cm?,
    heart_sounds?, murmurs?, jvp?, pedal_edema?,
    breath_sounds?, added_sounds?,
    pallor?: bool, cyanosis?: bool, clubbing?: bool, lymphadenopathy?: bool,
    additional_findings?: str
  }
  Response: ExaminationFindingsResponse (includes auto-calculated BMI)
  Audit: UPDATE examination_findings

GET /encounters/:id/examination [NEW in v2.1]
  Response: ExaminationFindingsResponse | null

GET /encounters/:id/documents
  Query: ?is_external=true|false
  Response: list[DocumentResponse]

GET /encounters/:id/medications
  Response: list[MedicationResponse]

GET /encounters/:id/timeline
  Response: list[TimelineEventResponse]

GET /encounters/:id/lab-summary [NEW in v2.3]
  Response: {
    encounter_id: int,
    categories: dict[str, list[LabResultItem]],
    trends: dict[str, list[dict]],  # longitudinal lab values across time
    missing_expected_tests: list[str],
    extraction_warnings_count: int,
    extraction_warnings: list[str]
  }

GET /encounters/:id/pipeline-status [NEW in v2.4]
  Response: {
    encounter_id: int,
    documents: list[{
      id: int,
      file_name: str,
      extraction_status: str,
      extraction_method: str,
      extracted_char_count: int,
      data_points: int,
      warnings_count: int
    }],
    total_extracted_data_points: int,
    summary_generation_possible: bool,
    blockers: list[str]
  }

GET /encounters/:id/category-completeness [NEW in v2.5]
  Response: CategoryCompletenessResponse {
    encounter_id: int,
    categories: list[{
      name: str,
      title: str,
      priority: str,
      status: "found" | "partial" | "missing",
      sources: list[{ hospital: str, is_external: bool, document_count: int }],
      data_point_count: int
    }],
    ready_to_generate: bool
  }
```

---

## 5. Documents & Extraction Pipeline (UC-01, UC-11, UC-13, UC-14, v2.5)

```
POST /encounters/:id/documents/upload [UPDATED in v2.4 / v2.5]
  Content-Type: multipart/form-data
  Body:
    file: File (PDF/JPEG/PNG, max 25MB)
    document_type?: str (optional classification hint)
    source_hospital?: str
    document_date?: date
    is_external?: bool
  Response: DocumentUploadResponse {
    id: int,
    file_name: str,
    is_external: bool,
    source_hospital?: str,
    source_hospital_name?: str,
    source_hospital_city?: str,
    document_date?: date,
    extraction_status: "completed" | "low_quality" | "failed",
    extraction_method: str,
    extracted_char_count: int,
    extracted_data_count: int,
    extraction_warnings_count: int,
    extraction_warnings: list[str],
    message: str
  }

POST /documents/:id/accept-extraction [NEW in v2.5]
  Body: {
    "accepted_items": list[int],
    "rejected_items": list[int],
    "modified_items": list[{ "id": int, "new_value": dict }]
  }
  Response: {
    "document_id": int,
    "accepted_count": int,
    "rejected_count": int,
    "modified_count": int,
    "pending_count": int
  }
  Audit: ACCEPT_EXTRACTION (with before/after diff for modified items)

POST /documents/:id/set-hospital [NEW in v2.5]
  Body: {
    "hospital_name": str,
    "hospital_city"?: str,
    "is_external": bool
  }
  Response: DocumentResponse
  Audit: UPDATE document_hospital

GET /documents/:id
  Response: DocumentDetailResponse (includes is_external, source_hospital, document_date, raw_text, structured_tables, extraction_method, extraction_attempts)

POST /documents/:id/re-extract [NEW in v2.4]
  Response: DocumentUploadResponse
  Behavior: Re-runs the full extraction pipeline on an existing document

GET /documents/:id/diagnostic [NEW in v2.4]
  Response: {
    document_id: int,
    file_name: str,
    file_type: str,
    file_size_bytes: int,
    extraction_method: str,
    extraction_attempts: list[dict],
    raw_text_length: int,
    raw_text_preview: str,
    structured_tables_count: int,
    pii_stripped_length: int,
    pii_strip_ratio: float,
    pii_items_stripped: list[str],
    document_type_classified: str,
    classification_confidence: float,
    extraction_prompt_used: str,
    extracted_data_count: int,
    extracted_data_types: list[str],
    extraction_warnings: list[str],
    llm_input_text_length: int,
    llm_input_preview: str,
    llm_response_length: int,
    llm_model_used: str,
    processing_time_seconds: float
  }

DELETE /documents/:id
  Response: 204
  Audit: DELETE document (soft)
```

---

## 6. Summaries (Discharge & Consultation) (UC-02, UC-08, UC-12, UPDATED in v2.5)

```
POST /encounters/:id/summary/generate [UPDATED in v2.5]
  Body: GenerateSummaryRequest { document_ids: list[int], regenerate?: bool }
  Notes: Node 7 strictly feeds ONLY "accepted" / "modified" ExtractedData grouped by category using data_category_mapping.py.
  Response: GenerateSummaryResponse {
    summary_id: int,
    version: int,
    status: "draft",
    summary_type: "discharge",
    sections: list[SummarySectionResponse],  # each section contains priority & section_format
    flags_count: int,
    generation_time_seconds: float
  }
  Behavior: Runs 11-section Inpatient Discharge Summary workflow and assigns card priority & format

POST /encounters/:id/consultation-summary/generate [UPDATED in v2.2]
  Body: GenerateSummaryRequest { document_ids: list[int], regenerate?: bool }
  Response: GenerateSummaryResponse {
    summary_id: int,
    version: int,
    status: "draft",
    summary_type: "consultation",
    sections: list[SummarySectionResponse],  # each section contains priority & section_format
    flags_count: int,
    generation_time_seconds: float
  }
  Behavior:
    1. Gathers external records, previous history, and current ExaminationFindings
    2. Runs 10-section Outpatient Consultation Summary workflow
    3. Assigns card priorities (CRITICAL / HIGH / MEDIUM / STANDARD) and formats (text / table / structured_form)
  Audit: GENERATE consultation_summary

GET /summaries/:id [UPDATED in v2.2]
  Response: DischargeSummaryDetailResponse {
    id: int,
    encounter_id: int,
    version: int,
    status: str,
    summary_type: "discharge" | "consultation",
    approved_by?: str,
    approved_at?: str,
    llm_model?: str,
    llm_provider?: str,
    generation_time_seconds?: float,
    flags_count: int,
    critical_alerts: list[CriticalAlert],  # NEW in v2.2: Auto-computed critical data points for alerts bar
    sections: list[SummarySectionResponse {
      id: int,
      section_key: str,
      section_title: str,
      content: str,
      sort_order: int,
      priority: "critical" | "high" | "medium" | "standard",  # NEW in v2.2
      section_format: "text" | "table" | "structured_form",   # NEW in v2.2
      is_edited: bool,
      edited_at?: str,
      auto_promoted: bool,
      flags?: list[str],
      evidence_links: list[EvidenceLinkResponse]
    }]
  }

GET /summaries/:id/sections [UPDATED in v2.2]
  Response: list[SummarySectionResponse]  # includes priority, section_format, auto_promoted

PATCH /summaries/:id/sections/:section_key [UPDATED in v2.2]
  Body: 
    # For text sections:
    { "content": "updated markdown text" }
    # OR for table sections (medications, labs):
    { "rows": [ { "drug_name": "...", "dose": "...", "frequency": "...", "route": "...", "status": "..." } ] }
    # OR for structured forms (imaging, procedures):
    { "form_data": { "ef": 52, "wall_motion": "...", "valves": "..." } }
  Response: SummarySectionResponse
  Audit: UPDATE summary_section (before/after state logged)

POST /summaries/:id/sections/:section_key/verify-flag [NEW in v2.2]
  Body: { "flag_text": str, "entity_id"?: int }
  Response: {
    "section": SummarySectionResponse,
    "remaining_flags_count": int,
    "recalculated_priority": "critical" | "high" | "medium" | "standard"
  }
  Behavior:
    1. Marks the targeted [VERIFY] flag as resolved by doctor.
    2. Recalculates card priority (if card was auto_promoted solely due to this flag, it is demoted to its natural priority).
    3. Decrements summary flags_count.
  Audit: VERIFY extracted_data

POST /summaries/:id/approve
  Body: { "approved_by": "Dr. K. S. Sharma" }
  Response: DischargeSummaryResponse { status: "approved", approved_at: "..." }
  Validation: Blocks if unresolved [VERIFY] flags exist (shows error with unresolved flag count)
  Audit: APPROVE summary

GET /summaries/:id/export/pdf
  Response: Binary PDF (formatted as Official Discharge Summary or Outpatient Consultation Note)
```

---

## 7. Audit & Compliance

```
GET /audit-logs
  Query: ?actor=&action=&entity_type=&page=1&page_size=50
  Response: PaginatedResponse<AuditLogResponse>

GET /audit-logs/summary
  Response: System audit metrics (total actions, AI generations, doctor edits, approvals)
```


---

## 8. Clinical Document Intelligence & Physician Review (v3.1)

Base path `/api/v1`.

| Method & path | Purpose |
|---|---|
| `GET /clinical-config/metadata` | Roles, specialties, A–W categories |
| `POST /encounters/{id}/clinical-documents/upload` | Multiformat upload (quarantines identity mismatches) |
| `GET /encounters/{id}/clinical-documents` | List documents |
| `GET /clinical-documents/{id}/pages`, `/file` | Pages and original file |
| `POST /clinical-documents/{id}/retry-stage`, `/resolve-quarantine` | Pipeline recovery |
| `GET /encounters/{id}/clinical-categories`, `/clinical-facts`, `/daily-records` | Extracted data views |
| `POST /encounters/{id}/clinical-summaries/generate`, `GET .../clinical-summaries` | Scoped summaries |
| `POST /reviews`, `POST /reviews/bulk`, `GET /encounters/{id}/reviews` | Physician review (bulk blocks high-risk/conflicting facts) |
| `GET /encounters/{id}/reports/export` | Draft-watermarked report export |

## 9. Factuality Verification & Research Benchmarks (v3.1)

| Method & path | Purpose |
|---|---|
| `POST /summaries/{id}/verify`, `GET .../verification`, `GET .../claims` | Claim-level verification |
| `GET /claims/{id}`, `GET /claims/{id}/evidence`, `POST /claims/{id}/review` | Claim detail and doctor review |
| `GET/POST /experiments`, `GET /experiments/{id}`, `/metrics`, `/comparison` | Benchmark runs; `configuration_json.exclude_synthetic=true` drops `SYNTHETIC` patients |

## 10. HIS, IPD/OPD, Notes, Patient 360° & Dataset Imports (v3.2)

| Method & path | Status codes / notes |
|---|---|
| `GET /auth/demo-accounts`, `POST /auth/login`, `GET /physicians/me` | Bearer session |
| `GET /physicians/me/dashboard` | Six live counters |
| `GET /physicians/me/patients` | `scope` ∈ `all`, `my`, `active_ipd`, `opd`, `discharged`, `followup`, `pending_review` |
| `GET /workspace/patients/check-duplicates` | Name/phone/MRN/DOB match |
| `POST /workspace/patients/register` | `201`; `409 POTENTIAL_DUPLICATE_PATIENT` unless `confirm_not_duplicate`; or `existing_patient_mrn` for a new encounter |
| `POST /workspace/patients/{ref}/encounters` | New OPD/IPD encounter |
| `POST /encounters/{id}/admit` | `201 Created`; `409` if OPD already terminal |
| `POST /encounters/{id}/discharge` | `200`; `409` if already `DISCHARGED` |
| `POST /encounters/{id}/complete` | OPD sign-off; `409` if converted |
| `GET/POST /encounters/{id}/assignments` | Care team |
| `GET /workspace/note-templates`; `GET/POST /encounters/{id}/notes`; `POST /notes/{id}/amend` | Notes and versioned amendments |
| `GET /workspace/patients/{ref}/overview`, `/categories`, `/search`, `/longitudinal` | Patient 360° (`403` if unauthorized) |
| `GET /imports/catalog`, `GET /imports`, `POST /imports/validate`, `POST /imports` | Dry-run and execute dataset import |
