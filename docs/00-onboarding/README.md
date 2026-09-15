# Cardio Discharge Summary AI Agent — Engineering & Architecture Hub

> **System Version:** v2.5 (Category Mapping, Hospital Source Detection & Doctor Confirmation Gate)  
> **Status:** Production-Ready & Formally Documented  
> **Tech Stack:** React 18 + TypeScript + Vite | FastAPI + Python 3.11+ | LangGraph 0.2+ | SQLite/PostgreSQL

---

## 1. Domain-Driven Documentation Hierarchy

This project uses an enterprise **4-Tier Documentation Taxonomy** to provide clean separation of concerns, zero-drift requirement tracking, and tailored onboarding for every engineering role.

```
docs/
├── 00-onboarding/
│   ├── README.md                      # [THIS FILE] Master System Index & Role-Based Reading Matrix
│   └── CLAUDE.md                      # Agent Prompt Rules, CLI Commands & Operational Guidelines
│
├── 01-product-requirements/           # Business Requirements & Clinical Specifications
│   ├── 01-project-scope-and-brd.md    # Business Vision, Problem Statement & Scope Boundaries
│   ├── 02-functional-requirements.md  # Detailed Functional Specs (FR-01 to FR-40)
│   ├── 03-use-cases-and-stories.md    # Clinical Use Cases (UC-01 to UC-14) + Gherkin User Stories
│   └── 04-non-functional-specs.md     # Latency, Reliability, HIPAA/NABH & Zero-Hallucination SLAs
│
├── 02-system-architecture/            # System & Engineering Architecture
│   ├── 01-system-architecture.md      # Dual-Plane Topology, Component Breakdown & ADRs
│   ├── 02-tech-stack-and-standards.md # Frontend, Backend, OCR & Library Version Locks
│   ├── 03-database-and-data-models.md # SQLAlchemy ORM Models, Pydantic v2 Schemas & Migrations
│   └── 04-api-specification.md        # Complete REST OpenAPI Contracts & Request/Response Payloads
│
├── 03-ai-and-clinical-pipeline/       # AI, LLM & Clinical Processing Engine
│   ├── AI_AGENTS_WORKFLOWS_AND_ALGORITHMS.md # Comprehensive Guide to Agents, Workflows & ML Algorithms
│   ├── 01-ai-agent-orchestration.md   # LangGraph StateGraph, Node State Transitions & Fallbacks
│   ├── 02-ocr-and-document-ingestion.md # pdfplumber, PyMuPDF, Tesseract & Indian Lab Table Parser
│   ├── 03-clinical-extraction-and-prompts.md # 10 Specialized Prompts & Hospital Source Detector
│   ├── 04-patient-timeline-and-diff.md # Chronological Synthesis & Medication Reconciliation
│   └── 05-zero-hallucination-grounding.md # Evidence Grounding Linker & LOINC Deterministic Validator
│
└── 04-governance-and-frontend/        # Frontend Design System, Governance & Quality Assurance
    ├── 01-ui-ux-design-system.md      # Priority Cards, Review Modal, Completeness & Tailwind Tokens
    ├── 02-security-privacy-and-pii.md # PII Redaction/Hydration, Local Storage & RBAC
    ├── 03-audit-trail-and-compliance.md # Immutable Audit Logs & Doctor Diff Tracking Engine
    └── 04-testing-and-eval-strategy.md # 28 Pytest Suites & LLM Grounding Evaluation Benchmark
```

---

## 2. Role-Based Reading Matrix

Follow your designated reading track to get up to speed quickly:

| Role / Persona | Recommended Reading Order | Est. Time |
| :--- | :--- | :---: |
| **Fullstack & Backend Engineers** | 1. [CLAUDE.md](file:///Users/apple/projects/cardio-summary-agent/docs/00-onboarding/CLAUDE.md)<br>2. [01-system-architecture.md](file:///Users/apple/projects/cardio-summary-agent/docs/02-system-architecture/01-system-architecture.md)<br>3. [03-database-and-data-models.md](file:///Users/apple/projects/cardio-summary-agent/docs/02-system-architecture/03-database-and-data-models.md)<br>4. [01-ai-agent-orchestration.md](file:///Users/apple/projects/cardio-summary-agent/docs/03-ai-and-clinical-pipeline/01-ai-agent-orchestration.md)<br>5. [04-api-specification.md](file:///Users/apple/projects/cardio-summary-agent/docs/02-system-architecture/04-api-specification.md) | **1.5 hrs** |
| **Frontend Engineers** | 1. [01-ui-ux-design-system.md](file:///Users/apple/projects/cardio-summary-agent/docs/04-governance-and-frontend/01-ui-ux-design-system.md)<br>2. [04-api-specification.md](file:///Users/apple/projects/cardio-summary-agent/docs/02-system-architecture/04-api-specification.md)<br>3. [03-use-cases-and-stories.md](file:///Users/apple/projects/cardio-summary-agent/docs/01-product-requirements/03-use-cases-and-stories.md) | **1 hr** |
| **Clinical Leads & Product Managers** | 1. [01-project-scope-and-brd.md](file:///Users/apple/projects/cardio-summary-agent/docs/01-product-requirements/01-project-scope-and-brd.md)<br>2. [02-functional-requirements.md](file:///Users/apple/projects/cardio-summary-agent/docs/01-product-requirements/02-functional-requirements.md)<br>3. [03-use-cases-and-stories.md](file:///Users/apple/projects/cardio-summary-agent/docs/01-product-requirements/03-use-cases-and-stories.md)<br>4. [05-zero-hallucination-grounding.md](file:///Users/apple/projects/cardio-summary-agent/docs/03-ai-and-clinical-pipeline/05-zero-hallucination-grounding.md) | **1 hr** |
| **Security, Compliance & QA** | 1. [04-non-functional-specs.md](file:///Users/apple/projects/cardio-summary-agent/docs/01-product-requirements/04-non-functional-specs.md)<br>2. [02-security-privacy-and-pii.md](file:///Users/apple/projects/cardio-summary-agent/docs/04-governance-and-frontend/02-security-privacy-and-pii.md)<br>3. [03-audit-trail-and-compliance.md](file:///Users/apple/projects/cardio-summary-agent/docs/04-governance-and-frontend/03-audit-trail-and-compliance.md)<br>4. [04-testing-and-eval-strategy.md](file:///Users/apple/projects/cardio-summary-agent/docs/04-governance-and-frontend/04-testing-and-eval-strategy.md) | **45 mins** |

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

# 3. Run Pytest Test Suite (28 Tests Passing)
cd backend
pytest tests/ -v
```
