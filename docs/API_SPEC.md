# API Specification

> **Document Version:** 2.2
> **Status:** FINALIZED (v2.2 Priority-Based Summary Cards & Inline Edit Mode)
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

## 2. Health & System

```
GET /health
  Response: { "status": "ok", "version": "2.2.0", "db": "connected", "llm": "available" | "unavailable" }

GET /system/config
  Response: { "environment": "local", "llm_provider": "anthropic" | "gemini", "storage": "local" }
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
    chief_complaint: str,
    encounter_type: "outpatient_consultation" | "inpatient",
    admitting_doctor?: str
  }
  Response: PatientRegisterResponse {
    patient: PatientResponse,
    encounter: EncounterResponse
  }
  Behavior:
    1. Auto-generates unique MRN: MRN-YYYY-NNNN (e.g., MRN-2026-0042)
    2. Creates Patient record
    3. Creates initial Encounter record with chief_complaint as primary notes
    4. Automatically logs CREATE audit trail
  Audit: REGISTER patient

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
```

---

## 5. Documents & External Records (UC-01, UC-11)

```
POST /encounters/:id/documents/upload [UPDATED in v2.1]
  Content-Type: multipart/form-data
  Body:
    file: File (PDF/JPEG/PNG, max 20MB)
    document_type?: str (optional classification hint)
    source_hospital?: str (NEW in v2.1 — e.g., "Apollo Chennai", "Fortis Escorts")
    document_date?: date (NEW in v2.1 — original issuance date)
    is_external?: bool (NEW in v2.1 — true for historical records from other hospitals)
  Response: DocumentResponse { id, file_name, is_external, source_hospital, document_date, extraction_status: "processing" }
  Behavior:
    1. Save file to data/documents/{mrn}/{encounter_id}/{filename}
    2. Extract raw text via PyMuPDF or Tesseract OCR
    3. Run clinical entity extraction
    4. Link extracted entities (diagnoses, baseline medications, past procedures)
  Audit: UPLOAD document (tagged as external or internal)

GET /documents/:id
  Response: DocumentDetailResponse (includes is_external, source_hospital, document_date, raw_text, ocr_confidence)

DELETE /documents/:id
  Response: 204
  Audit: DELETE document (soft)
```

---

## 6. Summaries (Discharge & Consultation) (UC-02, UC-08, UC-12, NEW in v2.2)

```
POST /encounters/:id/summary/generate [UPDATED in v2.2]
  Body: GenerateSummaryRequest { document_ids: list[int], regenerate?: bool }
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
