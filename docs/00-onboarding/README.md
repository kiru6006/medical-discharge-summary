# Cardio Discharge Summary & HIS Patient 360° — Engineering & Architecture Hub

> **System Version:** v3.2 (HIS IPD/OPD & Patient 360° Workspace + v3.1 Clinical Document Intelligence & Factuality Verification)  
> **Verification Status:** 74/74 pytest tests PASS | `tsc && vite build` PASS | Alembic Head `6b1c2d3e4f5a`  
> **Tech Stack:** React 18.3.1 + TypeScript + Vite | FastAPI + Python 3.11+ | LangGraph | SQLAlchemy 2.0 (SQLite / PostgreSQL)

---

## 1. Domain-Driven Documentation Hierarchy

```text
docs/
├── README.md                                 # Top-level documentation index
├── SCREENSHOTS.md                            # Visual use-case gallery (screenshots/)
│
├── 00-onboarding/
│   ├── README.md                             # [THIS FILE] Master Index & Role-Based Reading Matrix
│   └── CLAUDE.md                             # Pointer to canonical root ../../CLAUDE.md
│
├── 01-product-requirements/
│   ├── 01-project-scope-and-brd.md           # Business Vision, Problem Statement & Scope
│   ├── 02-functional-requirements.md         # Functional Specs (FR-01 to FR-40)
│   ├── 03-use-cases-and-stories.md           # Clinical Use Cases & User Stories
│   ├── 04-non-functional-specs.md            # Latency, Reliability, Privacy & Zero-Hallucination SLAs
│   ├── 05-document-intelligence-prd.md       # Multiformat Clinical Document Intelligence PRD
│   ├── 06-patient-registration-and-intake.md # Duplicate-Guarded Registration & Returning Encounters
│   ├── 07-ipd-opd-clinical-workflow.md       # Guarded OPD/IPD Transitions & OPD→IPD Conversion
│   ├── 08-physician-dashboard-and-directory.md # Live Counters & Lowercase Scope Filters
│   └── 09-patient-360-workspace.md           # 8 Groups / 31 Categories, Summary vs Detailed Views
│
├── 02-system-architecture/
│   ├── 01-system-architecture.md             # Dual-Plane Topology & Bounded-Context Packages (§9)
│   ├── 02-tech-stack-and-standards.md        # Library Locks (incl. React 18.3.1) & Monorepo Tree
│   ├── 03-database-and-data-models.md        # ORM Models (v2–v3.2), Migrations & Immutability (§8–§9)
│   └── 04-api-specification.md               # Complete REST API Contracts (v2–v3.2, §8–§10)
│
├── 03-ai-and-clinical-pipeline/
│   ├── AI_AGENTS_WORKFLOWS_AND_ALGORITHMS.md # Agents, Workflows & ML Algorithms Breakdown
│   ├── 01-ai-agent-orchestration.md          # LangGraph StateGraph & Fallbacks
│   ├── 02-ocr-and-document-ingestion.md      # pdfplumber, PyMuPDF, Tesseract & Multiformat Parsers
│   ├── 03-clinical-extraction-and-prompts.md # Specialized Prompts & Hospital Source Detector
│   ├── 04-patient-timeline-and-diff.md       # Longitudinal Synthesis & Medication Reconciliation
│   ├── 05-zero-hallucination-grounding.md    # Evidence Grounding & LOINC Deterministic Validator
│   ├── 06-encounter-level-verification.md    # Encounter-Scoped & Temporal Claim Verification
│   ├── 07-extraction-error-evaluation.md     # OCR vs Extraction vs Summary Error Attribution
│   └── 08-research-scope-and-limitations.md  # Clinical Research Boundaries & Limitations
│
├── 04-governance-and-frontend/
│   ├── 01-ui-ux-design-system.md             # Priority Cards, Patient 360° & Tailwind Tokens
│   ├── 02-security-privacy-and-pii.md        # PII Redaction/Hydration & Data Controls
│   ├── 03-audit-trail-and-compliance.md      # Immutable Audit Logs & Doctor Diff Tracking
│   ├── 04-testing-and-eval-strategy.md       # Test Strategy & Grounding Eval Links
│   ├── 05-physician-access-control.md        # 7 Seeded Demo Clinicians & Object-Level 403 Auth
│   ├── 06-clinical-and-his-test-scenarios.md # 14 Clinical + 18 HIS + 5 State-Machine Regressions
│   └── 07-implementation-status.md           # v3.2 Validation Matrix & Known Demo Limitations
│
├── 05-data-and-datasets/
│   ├── 01-dataset-catalog.md                 # Synthea, FHIR R4, UCI Heart & Restricted Governance
│   ├── 02-dataset-import-mapping.md          # Field Mappings, Codebook Safety & UCI Synthetic IDs
│   ├── 03-data-provenance.md                 # 5 Provenance Classes & Research Synthetic Exclusion
│   └── 04-synthetic-demo-data.md             # Deterministic 30-Patient / 72-Encounter Seed
│
├── adr/                                      # Architecture Decision Records (0001–0003)
└── archive/                                  # Historical v2 legacy flat specs & prompts
```

---

## 2. Role-Based Reading Matrix

| Role / Persona | Recommended Reading Order | Est. Time |
| :--- | :--- | :---: |
| **Fullstack & Backend Engineers** | 1. [CLAUDE.md](../../CLAUDE.md)<br>2. [01-system-architecture.md](../02-system-architecture/01-system-architecture.md)<br>3. [03-database-and-data-models.md](../02-system-architecture/03-database-and-data-models.md)<br>4. [04-api-specification.md](../02-system-architecture/04-api-specification.md)<br>5. [ADR 0001–0003](../adr/) | **1.5 hrs** |
| **Frontend Engineers** | 1. [01-ui-ux-design-system.md](../04-governance-and-frontend/01-ui-ux-design-system.md)<br>2. [09-patient-360-workspace.md](../01-product-requirements/09-patient-360-workspace.md)<br>3. [04-api-specification.md](../02-system-architecture/04-api-specification.md)<br>4. [ADR 0001 (Static Demo)](../adr/0001-static-demo-fallback-for-github-pages.md) | **1 hr** |
| **Clinical Leads & Product Managers** | 1. [05-document-intelligence-prd.md](../01-product-requirements/05-document-intelligence-prd.md)<br>2. [07-ipd-opd-clinical-workflow.md](../01-product-requirements/07-ipd-opd-clinical-workflow.md)<br>3. [09-patient-360-workspace.md](../01-product-requirements/09-patient-360-workspace.md)<br>4. [06-encounter-level-verification.md](../03-ai-and-clinical-pipeline/06-encounter-level-verification.md) | **1 hr** |
| **QA, Governance & Data Reviewers** | 1. [05-physician-access-control.md](../04-governance-and-frontend/05-physician-access-control.md)<br>2. [06-clinical-and-his-test-scenarios.md](../04-governance-and-frontend/06-clinical-and-his-test-scenarios.md)<br>3. [02-dataset-import-mapping.md](../05-data-and-datasets/02-dataset-import-mapping.md)<br>4. [eval/eval_report.md](../../eval/eval_report.md) | **45 mins** |

---

## 3. Quick Local Development Commands

```bash
# 1. Start Backend Dev Server (FastAPI on http://localhost:8000)
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# 2. Start Frontend Dev Server (Vite on http://localhost:5173)
cd frontend
npm run dev

# 3. Run Full Pytest Test Suite (74 Tests Passing)
cd backend
.venv/bin/pytest tests/ -q
```
