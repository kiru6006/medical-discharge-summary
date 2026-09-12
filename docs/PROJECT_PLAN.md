# Project Execution Plan

> **Status:** FINALIZED — v2.5 (Category Mapping, Hospital Source Detection & Doctor Confirmation Gate)
> **Duration:** 23 working days (Includes Phase 1–5, v2.1 Extensions, v2.2 Priority Cards, v2.3 Lab Pipeline, v2.4 Integrity + v2.5 Category Mapping)
> **Tool:** Claude Code
> **Quality Gates:** 5 checkpoints

---

## Phase 1: Foundation (Days 1–5)

### Day 1 — Scaffold + DB
- Monorepo setup: FastAPI + React 18 + Vite + Tailwind CSS + shadcn/ui.
- SQLAlchemy 2.0 ORM models, Alembic migrations, `make dev`.

### Day 2 — CRUD API + Repository
- BaseRepository, PatientRepository, EncounterRepository, AuditService.

### Day 3 — Document Upload + Text Extraction
- PyMuPDF PDF parsing + Pillow/Tesseract OCR pipeline.

### Day 4 — LangGraph Nodes 1-3 (PII + Classify + Extract)
- Node 1 PII scrub, Node 2 document classifier, Node 3 clinical extraction with Indian generic mapping.

### Day 5 — 🚧 QUALITY GATE 1
- Evaluation on de-identified test cardiology cases (`eval/run_eval.py`). Score threshold $\ge 80\%$.

---

## Phase 2: Core AI + API (Days 6–9)

### Day 6 — LangGraph Nodes 4-6 (Meds + Timeline + Risk)
- Node 4 medication reconciliation, Node 5 timeline builder, Node 6 TIMI/CHA₂DS₂-VASc risk calculation.

### Day 7 — LangGraph Nodes 7-10 (Summary + Evidence + Quality Check + PII)
- Node 7 11-section discharge summary, Node 8 evidence linker, Node 9 quality checks & priority classification, Node 10 PII restoration.

### Day 8 — Remaining API Endpoints
- Summary CRUD, priority cards & table patch support, PDF export, medication diffing, audit queries.

### Day 9 — 🚧 QUALITY GATE 2: End-to-End Pipeline
- Full backend validation: upload $\rightarrow$ extract $\rightarrow$ reconcile $\rightarrow$ summarize $\rightarrow$ approve $\rightarrow$ PDF.

---

## Phase 3: React Frontend & Priority Cards (Days 10–15)

### Day 10 — Shell + Dashboard + Search
- AppShell, PatientSearch (⌘K), PatientCard grid, QuickStats, routing.

### Day 11 — Patient Detail + Documents + Upload
- PatientHeader, UploadZone (react-dropzone), DocumentList, ExtractionStatus drawer.

### Day 12 — Priority Summary Cards Grid & Editors (NEW in v2.2)
- Sticky `CriticalAlertsBar` (critical labs >2x URL, deltas, verify counts, guideline gaps).
- `SummaryCardGrid` with 4 priority lanes (🔴 CRITICAL, 🟠 HIGH, 🟡 MEDIUM, 🟢 STANDARD) and Sort Toggle (Priority / Section Order).
- 4 Type-specific editors: `TextEditor`, `MedTableEditor` (dropdowns + add row + stopped strikethrough), `LabTableEditor`, `ImagingFormEditor` / `ProcedureFormEditor`.
- `VerifyFlagResolver` (one-click flag resolution + auto-demotion) and `GuidelineCheckDisplay`.

### Day 13 — Edit Mode State Polish & Interaction Buffer (NEW in v2.2)
- Card inline expansion with sibling dimming (`opacity-50`) and single-card edit guard in `summaryStore`.
- Keyboard bindings: `⌘S`/`Ctrl+S` save, `Esc` cancel, `↩️ Restore Original`.
- "Edited ✏️" badges and local-storage guided click-to-edit hints.

### Day 14 — Timeline + Medications + Compare
- Vertical TimelineView, 4-Pillars MedTable, CompareVisitsPage, AuditPage.

### Day 15 — Polish + Shortcuts + Error States
- Keyboard shortcuts, loading skeletons, responsive layout, toasts.

---

## Phase 4: Outpatient, External Records & System Validation (Days 16–18)

### Day 16 — Patient Registration & External Records Intake (UC-10, UC-11)
- `/patients/register` walk-in registration with auto MRN `MRN-YYYY-NNNN`.
- External document tagging (`source_hospital`, `document_date`, `is_external=true`) & History tab.

### Day 17 — Physical Exam Form & Consultation Summary Workflow (UC-12)
- `ExaminationForm` (vitals, BMI calculation, cardiac/respiratory findings).
- 10-section Outpatient Consultation Summary LangGraph workflow & prompt generator.

### Day 18 — 🚧 QUALITY GATE 3: Full Inpatient & Outpatient System Test

```
□ UC-10: Register walk-in patient -> Auto MRN generated -> Initial encounter created
□ UC-11: Upload external documents (Echo, Cath from outside hospital) with source hospital tag
□ UC-01: Upload current encounter records
□ UC-12: Enter physical examination findings -> Generate Consultation Summary
□ UC-02: Generate Inpatient Discharge Summary
□ NEW: Critical Alerts Bar displays outlier lab chips and guideline gaps
□ NEW: SummaryCardGrid renders 4 priority lanes with 2-column responsive layout
□ NEW: Clicking card opens inline editor with sibling dimming; MedTable has dropdowns
□ NEW: Resolving [VERIFY] flag recalculates card priority; ⌘S saves; Restore resets
□ UC-03: Longitudinal timeline displays external events with badge
□ UC-04: Compare visits diffs
□ UC-06: 4-Pillars medication check
□ UC-07: Grounded evidence citations clickable
□ UC-08: Approve and download official PDF
□ UC-09: Audit log tracks registration, external uploads, exam saves, edits, and approvals
```

---

## Phase 5: Lab Pipeline & Pipeline Integrity Hardening (Days 19–21) [NEW in v2.3 / v2.4]

### Day 19 — Dual Parser Strategy & Extraction Verification Gate (v2.3/v2.4)
- Install `pdfplumber 0.11+` for table-aware PDF extraction.
- Enhanced image preprocessing (adaptive threshold, deskew, noise removal) and OCR character normalization ($O \leftrightarrow 0, l \leftrightarrow 1$).
- Extraction verification gate: length $> 50$ chars, $\ge 3$ clinical keywords (`patient`, `diagnosis`, `report`, `test`, `result`, `mg`, `doctor`, `hospital`, `blood`, `urine`, `echo`, `medication`, `dose`).
- Safe PII stripper: preserves clinical numbers, dates, ages, and drug names; aborts if $>50\%$ text stripped.
- Database migration for `structured_tables`, `extraction_method`, `extracted_char_count`, and `extraction_attempts`.

### Day 20 — Strict Grounding, Specialized Prompts & Node 3.5 Lab Validation
- Embed universal `GROUNDING RULES` across all extraction and summary prompts.
- Implement 10 specialized extraction prompt templates (`extract_lab_report.py`, `extract_echo_report.py`, `extract_cath_report.py`, `extract_discharge_summary.py`, `extract_prescription.py`, `extract_progress_note.py`, `extract_operative_note.py`, `extract_referral.py`, `extract_imaging.py`, `extract_ecg_text.py`).
- Implement static reference configuration `backend/app/config/lab_reference.py` (`TEST_NAME_MAP`, `UNIT_NORMALIZATION`, `STANDARD_REFERENCE_RANGES`, `CARDIOLOGY_EXPECTED_PANELS`).
- Implement `node_03_5_validate.py` (sanity limits, decimal corrections, reference discrepancies, missing cardiology panels).
- Node 9 hallucination detector: rejects summary if $\ge 2$ ungrounded claims detected.

### Day 21 — Diagnostics, Summary Blocker & Visual Lab Cards (🚧 QUALITY GATE 4)
- Diagnostic endpoints: `GET /documents/:id/diagnostic`, `GET /encounters/:id/pipeline-status`, `POST /documents/:id/re-extract`, `GET /encounters/:id/lab-summary`.
- Summary Generation Blocker: disables generate button when 100% extractions failed.
- Visual Lab Card: 10 category groups, abnormality markers (`▲`, `▼`), and inline visual range bars.
- 🚧 **QUALITY GATE 4**: 100% pytest suite pass rate across 16 test modules and zero-hallucination validation on corrupted/empty PDFs.

---

## Phase 6: Category Mapping, Hospital Detection & Extraction Review Gate (Days 22–23) [NEW in v2.5]

### Day 22 — Category Mapping Registry & Automated Hospital Detection
- Implement `/backend/app/config/data_category_mapping.py` with `DOCUMENT_DATA_TYPE_CATEGORY_MAP` routing extracted entities to card categories (`key_imaging`, `medications`, `lab_summary`, `critical_labs`, `procedures`, `primary_diagnosis`, `secondary_diagnoses`, `comorbidities`, `hospital_course`, `follow_up_plan`, `condition`).
- Implement hospital detection heuristic matching 50+ major Indian hospital chains and cities; add `source_hospital_name`, `source_hospital_city`, `source_hospital_type`, `hospital_detection_method` to Document.
- Add `acceptance_status`, `accepted_at`, `accepted_by`, `rejection_reason`, and `target_category` to ExtractedData.
- Add `SystemSetting` table and configuration endpoints: `GET /system/config`, `PATCH /system/config`, `GET /patients/:mrn/hospitals`.

### Day 23 — Doctor Confirmation Gate & Category Completeness (🚧 QUALITY GATE 5)
- Implement `POST /documents/:id/accept-extraction` and `POST /documents/:id/set-hospital`.
- Implement `GET /encounters/:id/category-completeness` returning found/partial/missing status per card category with hospital provenance.
- Update Node 7 summary generation to strictly ingest only accepted/modified data grouped by category with hospital source tags.
- Build `ExtractionReviewModal.tsx` for reviewing, editing, accepting, or rejecting extracted items.
- Build `CategoryCompletenessDashboard.tsx` banner and `HospitalSourceTag.tsx` chip with facility popover.
- 🚧 **QUALITY GATE 5**: Full end-to-end multi-hospital scenario: upload external & internal reports, detect hospital provenance, review/accept items, verify completeness dashboard, and generate summary with hospital-tagged priority cards.
