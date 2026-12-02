# Cardiology Discharge Summary Agent — Architecture Specification

> **Document Version:** 2.5
> **Last Updated:** 2026-09-12
> **Status:** FINALIZED (v2.4 Integrity & Grounding + v2.5 Category Mapping, Hospital Detection & Doctor Confirmation Gate)
> **Reviewed As:** Sr Tech Architect · Sr Solution Architect · Sr Principal Engineer
> **Changes in v2.5:** Added Document-to-Category Auto-Mapping System, Automated Hospital Source Detection & Tagging, and Doctor Confirmation Review Permission Gate prior to summary generation.

---

## 1. System Overview

Web application that assists cardiologists in generating, reviewing, and approving AI-powered patient discharge summaries and outpatient consultation summaries using medical information extraction.

### 1.1 Core Principle

> **AI is a drafting tool, not a decision-maker.**
> Cardiologist reviews, corrects, approves every output. System never auto-publishes, auto-diagnoses, or auto-prescribes.
> **Zero Hallucination Rule:** The LLM must NEVER generate clinical content from training data. All extraction and summary generation is strictly grounded in verified document text. If extraction yields no usable clinical text, the system fails clearly rather than hallucinating.
> **Doctor Confirmation Gate:** Extracted clinical data must be confirmed/accepted by the doctor before it feeds into summary generation.

### 1.2 Design Philosophy

- **Web-first:** Runs in any modern browser. No install required.
- **Local-dev friendly:** `make dev` starts everything. No Docker/Redis/cloud needed for development.
- **Cloud-ready:** Same codebase deploys to cloud with config change only.
- **5-click workflow:** Login → Register / Search Patient → Upload/Select Records → Review Extraction → Generate Summary → Review + Approve.
- **Workflow agent, not chatbot:** No conversational UI. Deterministic pipeline with structured outputs.
- **Audit-complete:** Every AI action, doctor correction, approval logged with before/after state.
- **Extraction-Before-Generation Gate:** Summary generation is strictly BLOCKED until at least one document has successful, verified, and accepted extraction.

### 1.3 Clinical Use Cases Matrix

| Use Case | Title | Description | Primary Actor |
| :--- | :--- | :--- | :--- |
| **UC-01** | Upload Patient Records | Upload PDFs and scanned images for OCR parsing and clinical entity extraction | Cardiologist / Nurse |
| **UC-02** | Generate Discharge Summary | 11-section structured AI discharge summary for inpatient hospitalizations | Cardiologist |
| **UC-03** | Longitudinal Clinical Timeline | Chronological view of diagnostic, surgical, and therapeutic events | Cardiologist |
| **UC-04** | Compare Previous Visits | Longitudinal diff of diagnoses, medications, and LVEF across hospitalizations | Cardiologist |
| **UC-05** | View Extracted Clinical Data | Review raw extracted entities, OCR confidence, and source citations | Cardiologist |
| **UC-06** | Medication Reconciliation | Automated detection of added, stopped, continued, and dose-modified drugs | Cardiologist |
| **UC-07** | Inspect Evidence Grounding | Clickable sentence-level citations with confidence scores and source text | Cardiologist |
| **UC-08** | Review, Edit & Approve | Inline Markdown correction, `[VERIFY]` flag resolution, and PDF export | Attending Doctor |
| **UC-09** | Clinical Audit Trail | Immutable log of all mutations with before/after state diffs | Administrator / Auditor |
| **UC-10** | **First-Time Patient Registration** | Register new walk-in patient, auto-generate MRN, and create initial encounter | Front-Desk / Doctor |
| **UC-11** | **External Records Intake** | Tag and process historical records from other hospitals (with source hospital and date) | Cardiologist / Front-Desk |
| **UC-12** | **Outpatient Consultation Summary** | Generate consultation summary from external records + structured examination findings | Cardiologist |
| **UC-13** | **Lab Report Processing & Validation** | Table-aware parsing (pdfplumber), OCR numerical error correction, and deterministic validation (Node 3.5) | Cardiologist / Lab Staff |
| **UC-14** | **Extraction Diagnostics & Recovery** | Full pipeline inspection, per-document diagnostics, and one-click re-extraction | Attending Doctor / Support |
| **UC-15** | **Category Mapping & Doctor Review Gate** | Review extracted entities, accept/reject data points, and auto-map to category cards | Attending Doctor |

---

---

## 2. High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                               Browser                                  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                   React SPA (Vite + TypeScript)                  │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────────┐  │  │
│  │  │ Registration │ │ Patient      │ │ Summary Module           │  │  │
│  │  │ Module       │ │ Module       │ │ (Priority Cards & Edit)  │  │  │
│  │  └──────────────┘ └──────────────┘ └──────────────────────────┘  │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────────┐  │  │
│  │  │ Document &   │ │ Physical     │ │ Medication &             │  │  │
│  │  │ Records      │ │ Exam Form    │ │ Reconciliation           │  │  │
│  │  └──────────────┘ └──────────────┘ └──────────────────────────┘  │  │
│  │  ┌──────────────────────────────────────────────────────────┐  │  │
│  │  │ Critical Alerts Bar (Sticky, Multi-tab)                  │  │  │
│  │  └──────────────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
                                    │ HTTP / REST
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend Layer                           │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ REST Endpoints (/api/v1)                                         │  │
│  │  ├── /patients (Registration, Search, Records, History)          │  │
│  │  ├── /encounters (Details, Examination Findings)                 │  │
│  │  ├── /documents (PyMuPDF & Tesseract OCR Parser)                 │  │
│  │  ├── /summaries (LangGraph Pipeline, Priority Cards, Edits)      │  │
│  │  └── /audit-logs (Immutable Mutation History)                    │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Service & Orchestration Engine                                    │  │
│  │  ├── LangGraph Discharge & Consultation State Machine            │  │
│  │  ├── Quality Check & Priority Classification Engine              │  │
│  │  ├── Deterministic Medication Reconciler & Generic Mapper        │  │
│  │  └── Sentence-Level Grounding & Citation Linker                  │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Data Layer (SQLAlchemy 2.0 ORM + Alembic Migrations)             │  │
│  │  └── SQLite (Local Dev) / PostgreSQL (Cloud Prod)                │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Deployment Topology

### 3.1 Development (Local)

| Component | Runtime | Port |
|---|---|---|
| React (Vite dev server) | `npm run dev` | 5173 |
| FastAPI | `uvicorn` | 8000 |
| SQLite | File-based | `./data/cardio.db` |
| Document Storage | Local filesystem | `./data/documents/` |

Vite proxies `/api/*` → `localhost:8000`. Single `make dev` starts both.

### 3.2 Production (Cloud)

| Component | Runtime | Endpoint |
|---|---|---|
| React | Static build served by FastAPI (or Nginx/CDN) | app.domain.com |
| FastAPI | Docker container (ECS/Cloud Run/Railway) | app.domain.com/api |
| PostgreSQL | Managed (RDS/Cloud SQL/Supabase) | Internal |
| S3 | Object storage | Internal |
| Redis + Celery | Async task queue (multi-user) | Internal |
| Auth | JWT (simple) or Keycloak (enterprise) | Integrated |

### 3.3 Future Platforms

| Platform | Approach | Timeline |
|---|---|---|
| **Mobile** | PWA first (installable, offline cache). React Native if native features needed. | Post-MVP Phase 2 |
| **Desktop** | Tauri (lighter than Electron, ~5MB vs ~150MB). Same React frontend. | Post-MVP Phase 3 |

### 3.4 Migration Contract

Same codebase, config-only switching. Zero code branching.

```python
# config.py
ENVIRONMENT = "development"  # or "production"
DATABASE_URL = "sqlite:///./data/cardio.db"  # or "postgresql://..."
STORAGE_BACKEND = "local"  # or "s3"
LLM_PROVIDER = "anthropic"  # or "gemini" / "ollama"
AUTH_ENABLED = False  # True in production
ASYNC_PROCESSING = False  # True in production (Redis + Celery)
SERVE_STATIC = False  # True when FastAPI serves React build
```

---

## 4. Security & Compliance

### 4.1 Development Mode
- No auth (single user, localhost)
- CORS allows localhost origins only
- PII stripped before LLM calls (always, regardless of mode)

### 4.2 Production Mode
- JWT auth with role-based access (Cardiologist, Administrator, Front-Desk)
- HTTPS everywhere, TLS 1.3
- CORS restricted to production domain
- Data encryption at rest (Postgres TDE, S3 SSE)
- Audit log immutability (append-only, no UPDATE/DELETE)
- DPDP Act 2023 compliance: consent tracking, retention policies, right to erasure
- Session timeout: 30 min idle

### 4.3 PII Handling in LLM Calls

```
CRITICAL RULE — ALL ENVIRONMENTS:
─────────────────────────────────────────────────
Raw patient text → PII Stripper → LLM API call
                                      ↓
                               Structured output
                                      ↓
                               PII Re-inserter → Stored locally/in DB
─────────────────────────────────────────────────
LLM never sees: patient name, MRN, phone, address, Aadhaar, insurance policy.
LLM receives: "Patient [P1], aged 62, male, presented with..."
```

---

## 5. Performance Targets

| Metric | Target |
|---|---|
| Patient Registration + MRN creation | < 300ms |
| Document upload + text extraction | < 5s for 20-page PDF |
| Clinical data extraction (LLM) | < 15s per document |
| Full discharge / consultation summary generation | < 30s for complete encounter |
| UI initial load (dev) | < 2s |
| UI initial load (prod, static build) | < 1s |
| Patient search | < 200ms |
| Summary section edit → save | < 500ms |
| Card expand/collapse transition | < 100ms |
| Edit mode save | < 500ms |

---

## 6. Error Handling Strategy

| Failure | Handling |
|---|---|
| Duplicate MRN on registration | Auto-retry with incremented sequence number |
| LLM API timeout | Retry 3x exponential backoff (2s, 4s, 8s). Show "Generation delayed" + retry button. |
| LLM API down | Show cached extraction if available. Block new generation with clear message. |
| Corrupt PDF upload | Return: "Unable to extract text. Try re-scanning." |
| OCR low confidence | Flag document: "Low quality scan — manual review required." |
| Extraction confidence < 0.7 | Mark fields with [VERIFY]. Highlight amber in UI. |
| Network loss mid-generation | Frontend polls for completion. Backend saves partial state. Resumable. |

---

## 7. Out of Scope — MVP

- ECG AI / echo image AI / automated diagnostic vision
- Drug interaction checking / real-time alerting engine
- Voice input / dictation
- Wearable integration
- Multi-user real-time collaborative typing (Google Docs style)
- Real-time EMR integration (FHIR/HL7 direct hook)
- Patient portal / patient-facing app
- Automated insurance claim settlement

---

## 8. Architectural Decisions Log

| ADR | Decision | Rationale | Trade-off |
|---|---|---|---|
| ADR-001 | React over Angular | Developer proficiency + Claude Code generation quality | — |
| ADR-002 | Web-first over Electron | Faster to ship, no packaging overhead, browser ubiquitous | No offline support (acceptable: LLM needs internet anyway) |
| ADR-003 | SQLite for dev, Postgres for prod | Zero-config dev, production-grade prod. SQLAlchemy abstracts both. | Must test Postgres before prod deploy |
| ADR-004 | PII stripping before LLM calls | Patient data protection, regulatory compliance | Slight extraction quality loss on anonymized text |
| ADR-005 | LangGraph over single-prompt | Multi-step pipeline, intermediate audit, independently testable nodes | More complex but each node is isolated |
| ADR-006 | Dual Summary Workflows | Separate templates for Inpatient Discharges vs Outpatient Consultations | Two prompt paths, unified node extraction engine |
| ADR-007 | shadcn/ui over MUI | Copy-paste ownership, Tailwind-native, Claude Code generates well | Fewer out-of-box components. Offset by Tailwind. |
| ADR-008 | TanStack Table over ag-grid | Free, sufficient for MVP, lighter bundle | ag-grid for enterprise features later if needed |
| ADR-009 | Structured Physical Exam Entity | Dedicated ExaminationFindings entity linked to encounter | Extra entity vs free text, but enables reliable clinical grounding |
| ADR-010 | External Records Tagging | Isolate external documents with source hospital + date metadata | Requires doctor/front-desk tagging on upload |
| ADR-011 | Priority-Based Summary Cards | Group clinical summary sections into 4 priority lanes (Critical, High, Medium, Standard) | 2-column grid layout vs flat document view; faster clinical triage |
| ADR-012 | Inline Card Edit Mode | Edit in-place with sibling card dimming rather than modal / slide-out | Retains contextual spatial awareness for doctor; requires dedicated type-specific editors |

---

## ## NEW in v2.1: Clinical User Journeys (Inpatient vs Outpatient)

### Journey A: First-Time Outpatient Walk-In with External Records (UC-10, UC-11, UC-12)
1. **Front-Desk / Cardiologist** opens `/patients/register`.
2. Fills in demographic details, referring doctor/hospital, insurance text, and chief complaint.
3. System auto-generates `MRN-2026-XXXX` and creates initial `outpatient_consultation` encounter.
4. Screen redirects immediately to Patient Dossier with **Documents** tab active.
5. Doctor uploads prior hospital records (Echo, Cath report from previous hospital), tagging `source_hospital="Apollo Chennai"`, `document_date="12/04/2024"`, and `is_external=true`.
6. Doctor switches to **History** tab to review auto-aggregated comorbidities and baseline medications.
7. Doctor completes physical examination on the **ExaminationForm** (vitals, BP, heart sounds, murmurs, edema).
8. Doctor clicks **"Generate Consultation Summary"** $\rightarrow$ Agent synthesizes 10-section Outpatient Consultation Note grounded in both external records and physical exam findings.
9. Doctor reviews, edits if needed, signs, and exports Consultation PDF.

### Journey B: Inpatient Admission & Discharge Summary (UC-01 to UC-08)
1. Patient admitted to CCU/Ward with acute presentation.
2. Clinical notes, lab reports, angiography, and echo scans uploaded to current encounter (`is_external=false`).
3. Doctor clicks **"Generate Discharge Summary"** $\rightarrow$ Agent runs 11-section Discharge Workflow.
4. Doctor resolves `[VERIFY]` tags, checks 4-Pillar guideline compliance, and approves summary.
5. Official Discharge Summary PDF generated with hospital seals.

---

## ## NEW in v2.3 — Lab Report Pipeline Architecture

### 1. Dual PDF Parser Strategy
- **pdfplumber (v0.11+)**: Dedicated table-aware PDF parser. Extracts row-column aligned tabular matrices for lab panels (CBC, LFT, RFT, Lipid).
- **PyMuPDF (fitz)**: High-speed text stream parser for narrative documents (discharge summaries, referral letters).
- **Adaptive Fallback**: For each uploaded PDF page, the pipeline attempts `pdfplumber.extract_tables()` first. If tabular structures are found, structured table JSON is preserved; otherwise, PyMuPDF plain text extraction is used.

### 2. Node 3.5 Deterministic Validation Layer
- Operates immediately after extraction without LLM overhead.
- Compares numerical results against sanity limits and reference intervals.
- Detects OCR decimal errors ($132\,\text{g/dL} \rightarrow 13.2\,\text{g/dL}$ check) and flags discrepancies.
- Computes `missing_expected_tests` against standard cardiology diagnostic panels.

---

## ## NEW in v2.4 — Pipeline Integrity & LLM Grounding Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Document Extraction & Verification Pipeline              │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                         ┌────────────▼────────────┐
                         │   File Upload & Format   │
                         └────────────┬────────────┘
                                      │
            ┌─────────────────────────┼─────────────────────────┐
            │                         │                         │
            ▼                         ▼                         ▼
   ┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
   │ Table-Heavy PDF │       │  Narrative PDF  │       │  Scanned Image  │
   │  (pdfplumber)   │       │    (PyMuPDF)    │       │ (Preproc + OCR) │
   └────────┬────────┘       └────────┬────────┘       └────────┬────────┘
            │                         │                         │
            └─────────────────────────┼─────────────────────────┘
                                      │
                                      ▼
                   ┌──────────────────────────────────────┐
                   │    Document Text Verification Gate   │
                   │    • Char count > 50 chars           │
                   │    • >= 3 Medical Keywords           │
                   │    • Non-ASCII garbage ratio < 20%   │
                   └──────────────────┬───────────────────┘
                                      │
                     ┌────────────────┴────────────────┐
                     │ Passed                          │ Failed
                     ▼                                 ▼
        ┌─────────────────────────┐       ┌─────────────────────────┐
        │ Safe PII Stripper       │       │ extraction_status=FAILED│
        │ • Retains Clinical Data │       │ Block Summary Button    │
        └────────────┬────────────┘       └─────────────────────────┘
                     │
                     ▼
        ┌─────────────────────────┐
        │ Node 2: Classifier      │
        └────────────┬────────────┘
                     │
     ┌───────────────┼───────────────┬───────────────┐
     ▼               ▼               ▼               ▼
┌──────────┐   ┌──────────┐    ┌──────────┐    ┌──────────┐
│Lab Report│   │Echo /Cath│    │Prescript │    │Discharge │ (10 Type-Specific
│Extractor │   │Extractor │    │Extractor │    │Extractor │  Prompt Handlers)
└────┬─────┘   └────┬─────┘    └────┬─────┘    └────┬─────┘
     │              │               │               │
     ▼              └───────────────┼───────────────┘
┌──────────┐                        │
│Node 3.5  │                        │
│Lab Valid.│                        │
└────┬─────┘                        │
     │                              │
     └──────────────┬───────────────┘
                    ▼
       ┌──────────────────────────┐
       │ Reconciliation, Timeline │
       └────────────┬─────────────┘
                    │
                    ▼
       ┌──────────────────────────┐
       │ Node 7: Summary Generator│
       │ (Strict Grounding Rules) │
       └────────────┬─────────────┘
                    │
                    ▼
       ┌──────────────────────────┐
       │ Node 9: Quality Check    │
       │ & Hallucination Detector │
       └──────────────────────────┘
```

### 1. Verification Gate Before Downstream Ingestion
- Checks length ($> 50$ characters), clinical keyword presence ($\ge 3$ terms from `"patient"`, `"diagnosis"`, `"report"`, `"test"`, `"result"`, `"mg"`, `"doctor"`, `"hospital"`, `"date"`, `"blood"`, `"urine"`, `"echo"`, `"history"`, `"discharge"`, `"medication"`, `"dose"`), and OCR confidence.
- Documents failing verification are tagged `extraction_status="failed"` with actionable diagnostic explanations.

### 2. Strict LLM Grounding & Zero-Hallucination Enforcement
- All system prompts mandate: extract **ONLY** what is explicitly written in the provided text.
- If data is absent, the LLM outputs `[NO DATA AVAILABLE — this information was not found in the uploaded documents]`.
- Node 9 cross-verifies all factual assertions in the summary against extracted data. Summaries with $\ge 2$ ungrounded claims are rejected.


---

## 9. Bounded-Context Domain Modules (v3.1–v3.2)

New capabilities live in package-by-feature modules under `backend/app/`, alongside the legacy `routes/ → services/ → repositories/` layering:

| Package | Responsibility |
|---|---|
| `clinical_workspace/` | HIS registration, IPD/OPD, care team, notes, Patient 360°, demo seed, clinician auth |
| `clinical_intelligence/` | Multiformat parsing, security checks, A–W fact extraction, physician review |
| `verification/` | Claim extraction, evidence retrieval, factuality verification, research experiments |
| `imports/` | Dataset adapters (UCI Heart, Synthea, FHIR) with provenance |

Each package owns its models, schemas and service; HTTP routes stay in `app/routes/`. Rationale and trade-offs: see [ADR 0003](../adr/0003-modular-bounded-contexts.md). Demo-mode decisions: [ADR 0001](../adr/0001-static-demo-fallback-for-github-pages.md), [ADR 0002](../adr/0002-demo-clinician-session-auth.md).
