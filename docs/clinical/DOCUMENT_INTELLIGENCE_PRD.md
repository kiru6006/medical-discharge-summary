# Clinical Document Intelligence, Patient Record Extraction & Physician Verification — PRD & Capability Audit

> **Status:** Active Implementation (v3.1)
> **Scope:** Enhancement to existing Cardiology Discharge Summary AI Agent (`cardio-summary-agent`)
> **Clinical Boundary:** Extracts, organizes, summarizes, and verifies documented clinical evidence. Does **not** independently diagnose patients or prescribe treatment.

---

## 1. Mandatory Existing Application Audit & Capability Assessment Matrix

| Capability | Existing Implementation | Reusable | Missing | Required Enhancement |
|---|---|---|---|---|
| **Patient management** | `Patient` model (`backend/app/models/db.py`), `PatientService`, `PatientRegistrationPage.tsx`, `PatientDetailPage.tsx`, MRN lookup & search | **Yes** (`Patient`, `PatientRepository`, `patients.py` routes) | Cross-patient upload mismatch quarantine guard | Add patient identity verification & quarantine check during document ingestion (`file_security.py`) |
| **Hospital encounter** | `Encounter` model (inpatient/outpatient/follow_up), `EncounterService`, multi-visit comparison (`CompareVisitsPage.tsx`) | **Yes** (`Encounter`, `EncounterRepository`) | Multi-department daily clinical record aggregation | Add daily multi-professional encounter view (`daily-records` API + `DailyAssessmentView.tsx`) |
| **Document ingestion** | `Document` model, `DocumentService`, PDF/JPEG/PNG upload, batch upload (`UploadZone.tsx`) | **Yes** (`Document`, storage layout, `DocumentRepository`) | DOCX/XLSX/CSV/TXT/RTF/HTML/TIFF adapters, SHA-256 duplicate check, magic-byte/macro security, prompt-injection detection, role/author/department metadata, 14-state lifecycle, stage-level `ProcessingJob` retry | Extend `Document` metadata + add modular format adapters, security validator, quarantine flow, and stage-level `ProcessingJob` |
| **OCR** | `PyMuPDF` + `Pillow` + `pytesseract` in `document_service.py` | **Yes** (PDF & image base routines) | Page-level `DocumentPage` persistence, separate original vs processed image storage, handwriting uncertainty detection, TIFF support | Add `DocumentPage` model, image preprocessing preserving original separately, handwriting ambiguity flags |
| **Table extraction** | `pdfplumber` table extraction stored in `Document.structured_tables` | **Yes** (`pdfplumber` integration) | Row/column `EvidenceSpan` linking, XLSX/CSV/DOCX table extraction, chart/graph extraction metadata | Add `EvidenceSpan` with `table_row`/`table_col` + multi-format table & chart extractors |
| **Clinical entity extraction** | `ExtractedData`, 10 prompts in `backend/agents/prompts/`, Node 3.5 `lab_reference.py` validator | **Yes** (`lab_reference.py`, `hospital_detector.py`, `ExtractedData`) | 4 orthogonal statuses (extraction, clinical event, verification, review), negation/uncertainty capture, planned vs completed procedure, ordered vs administered med, nutrition/nursing/rehab extraction, duplicate vs conflict detection | Add `ClinicalFact` (4-layer architecture), deterministic + rule-grounded multidisciplinary extractor, duplicate & conflict detector |
| **Clinical classification** | 10 document types + 11 summary cards (`data_category_mapping.py`) | **Yes** (`data_category_mapping.py` for existing discharge cards) | Page-level mixed-PDF classification, 23 Master Clinical Report Categories (`A`–`W`), 17+ configurable healthcare roles & 9+ specialties | Add `constants.py` with `A`–`W` master categories, configurable roles/specialties, page-level classifier, Category `W` unclassified fallback |
| **Summary generation** | LangGraph 10-node discharge & consultation summary pipeline (`summary_service.py`) | **Yes** (`DischargeSummary`, `SummarySection`, `SummaryService`) | Multi-level summaries (document, category, daily, encounter, longitudinal, discharge draft) with unreviewed warnings & immutable versioning | Add `ClinicalReportSummary` service & versioned multi-scope generator |
| **Evidence mapping** | `EvidenceLink` (sentence-level during generation), `EvidencePopover.tsx` | **Yes** (UI popover pattern, raw document store) | Independent `EvidenceSpan` (offsets, bounding box, row/col), full 10-hop chain Patient→Encounter→Document→Page→Span→Fact→Claim→Verification→Review | Add `EvidenceSpan` + independent `EvidenceRetriever` querying raw source text/pages/tables directly |
| **Physician verification** | Doctor confirmation gate (`accept-extraction`), `[VERIFY]` tag resolution, `AuditLog` | **Yes** (`AuditService`, `AuditLog`, confirmation gate pattern) | Non-destructive Layer-4 `PhysicianReview`, mandatory correction reasons, specialist assignment/escalation, re-review trigger on new conflicting docs, 3-panel side-by-side workspace, safe bulk review | Add `PhysicianReview` model, responsibility matrix, re-review trigger, and 3-panel `ExtractedInformationWorkspace.tsx` |
| **Research factuality & hallucination verification** | Phase 1 DB models & schemas (`backend/app/verification/models.py`, `schemas.py`) | **Yes** (6 SQLAlchemy models + Pydantic schemas + Alembic migration) | Claim extractor, independent evidence retriever, 3-tier hybrid verifier, temporal/longitudinal delta verifier, H1–H8 taxonomy, omission detector, error-origin tracer (14 origins), baseline vs proposed experiment runner & metrics, Research UI | Implement full `backend/app/verification/` engine, routes, and `FactualityVerificationView.tsx` |

---

## 2. Four-Layer Clinical Information Architecture

1. **Layer 1 — Original Source:** Immutable uploaded file, SHA-256 checksum, `Document`, `DocumentPage` original image & native text.
2. **Layer 2 — Extracted Information:** Immutable initial extraction output (`DocumentPage` OCR/tables/charts, `EvidenceSpan`, `ClinicalFact` original text/value/unit/confidence/parser version). Never overwritten by human edits.
3. **Layer 3 — AI-Generated Summaries:** Versioned `ClinicalReportSummary` (document/category/daily/encounter/longitudinal/discharge_draft) and `DischargeSummary` + atomic `SummaryClaim` entities.
4. **Layer 4 — Physician-Reviewed Information:** `PhysicianReview` records storing original value, reviewed value, decision, correction reason, reviewer identity/role, timestamp, and versioned audit trail.

---

## 3. Architectural Constraints & Safety Rules

- Preserve 100% backward compatibility with existing patient, encounter, document, summary, medication, timeline, and audit endpoints and all 33 existing backend tests.
- Local-first operation (SQLite + local filesystem + deterministic/offline verification with optional Anthropic/Gemini/Ollama adapters). Zero Redis, Kafka, Celery, or Kubernetes dependencies.
- Document content is strictly untrusted data; prompt injection attempts are logged and neutralized.
- Never fabricate clinical findings, convert missing history into negative findings, or mark drafts as approved clinical reports.
