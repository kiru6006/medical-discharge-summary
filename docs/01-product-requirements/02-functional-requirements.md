# Functional Requirements Specification (FRS)

> **Document ID:** DOC-02-FRS  
> **Status:** FINALIZED — v2.5

---

## 1. Requirement Inventory Matrix

| Requirement ID | Module / Area | Description | Priority |
| :--- | :--- | :--- | :---: |
| **FR-01** | Patient Registration | Register patient with MRN, Demographics, Encounter Type (Inpatient vs. Outpatient), and Referring Doctor/Hospital. | **P0** |
| **FR-02** | Multi-Document Upload | Support simultaneous upload of multiple PDFs and images with drag-and-drop and pre-upload confirmation popup. | **P0** |
| **FR-03** | Document Preprocessing | Dual-engine parsing (`pdfplumber` for tabular lab reports + `PyMuPDF` for narrative text + `Tesseract` for OCR). | **P0** |
| **FR-04** | Document Classification | Automatically classify document into 1 of 10 types (`lab_report`, `echo_report`, `ecg_report`, `cath_lab`, `prescription`, `discharge_summary`, `referral_letter`, `progress_notes`, `op_note`, `other`). | **P0** |
| **FR-05** | Hospital Source Detection | Detect source hospital name (50+ Indian chains: Apollo, Fortis, Max, AIIMS, Narayana, etc.) and flag if external. | **P1** |
| **FR-06** | Type-Specific Extraction | Extract clinical entities using 10 specialized LLM extraction prompts with strict text grounding. | **P0** |
| **FR-07** | Deterministic Lab Validation | Validate extracted lab values against sanity bounds (`backend/app/config/lab_reference.py`), auto-correct missing OCR decimals, and flag critical highs/lows. | **P0** |
| **FR-08** | Doctor Confirmation Gate | Require doctor review and confirmation (`POST /documents/:id/accept-extraction`) before extracted data is included in summary prompts. | **P0** |
| **FR-09** | Category Auto-Mapping | Map accepted data points to designated clinical categories (`demographics`, `admission_vitals`, `clinical_history`, `lab_summary`, `critical_labs`, `key_imaging`, `interventions`, `hospital_course`, `discharge_medications`, `followup_plan`). | **P0** |
| **FR-10** | Medication Reconciliation | Compare pre-admission, in-hospital, and discharge medications; flag discontinuations, dose alterations, and potential drug interactions. | **P0** |
| **FR-11** | Clinical Timeline Synthesis | Build an interactive chronological timeline of all interventions, procedures, and clinical events. | **P1** |
| **FR-12** | Summary Generation | Generate structured discharge summary or 10-section outpatient consultation summary with zero hallucinations. | **P0** |
| **FR-13** | Exact Evidence Grounding | Every claim and value in the generated summary must link to its source document ID, page number, and original text snippet. | **P0** |
| **FR-14** | Cardiology Quality Alerts | Automatically detect high-risk clinical findings: LVEF $\le 35\%$, Creatinine $> 2.0$, missed antiplatelet therapy. | **P0** |
| **FR-15** | Priority Summary Cards | Organize summary into High, Medium, and Standard priority lanes with quick-action review controls. | **P1** |
| **FR-16** | Inline Edit & Approval | Allow doctor to edit any section inline with visual diffs and electronically sign off/approve the final summary. | **P0** |
| **FR-17** | Immutable Audit Trail | Record every doctor modification, acceptance, rejection, and approval with before/after diffs in `audit_logs`. | **P0** |
| **FR-18** | Multi-Format Export | Export finalized summaries to PDF and formatted text for hospital EHR ingestion. | **P1** |
| **FR-19** | Token Telemetry | Track token usage, model execution latencies, and pipeline diagnostics across all nodes. | **P1** |
| **FR-20** | Home Hospital Config | Configure hospital name, logo, and automated acceptance rules via system settings. | **P2** |
