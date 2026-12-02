# Tech Stack Specification

> **Status:** FINALIZED — v2.5 (Category Mapping, Hospital Source Detection & Doctor Confirmation Gate)
> **Change from v1:** Removed Electron. Added production serve via FastAPI.
> **Change in v2.1:** Added Registration, External records ingestion, and Outpatient Consultation summary workflow.
> **Change in v2.2:** Added Priority Summary Cards, Inline Edit Mode, and Critical Alerts Bar.
> **Change in v2.3 & v2.4:** Added `pdfplumber` 0.11+ for table-aware PDF extraction, `backend/app/config/lab_reference.py`, Node 3.5 validation node, and 10 document type-specific prompt extractors with strict grounding rules.
> **Change in v2.5:** Added `backend/app/config/data_category_mapping.py`, `ExtractionReviewModal.tsx`, `CategoryCompletenessDashboard.tsx`, and `HospitalSourceTag.tsx`.

---

## Frontend

| Technology | Version | Purpose |
|---|---|---|
| React | 18.3+ | UI framework |
| TypeScript | 5.5+ | Type safety, strict mode |
| Vite | 5.x | Build + dev server + HMR |
| React Router | 6.x | Client-side routing |
| Zustand | 4.x | State management |
| TanStack Query | 5.x | Server state, caching |
| TanStack Table | 8.x | Data tables |
| Tailwind CSS | 3.4+ | Utility-first styling |
| shadcn/ui | latest | Component library (copy-paste) |
| Lucide React | latest | Icons |
| react-dropzone | 14.x | File upload drag-and-drop |
| date-fns | 3.x | Date formatting |
| sonner | latest | Toast notifications |
| react-markdown | 9.x | Render summary sections |
| recharts | 2.x | Vitals/lab trend sparklines |
| zod | 3.x | Runtime validation |

### shadcn/ui Components Required

```
button card input label tabs badge dialog popover
separator skeleton alert alert-dialog dropdown-menu
scroll-area sheet textarea tooltip avatar command
table collapsible progress
```

---

## Backend

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.11+ | Runtime |
| FastAPI | 0.111+ | API framework + static file serving (prod) |
| Uvicorn | 0.30+ | ASGI server |
| SQLAlchemy | 2.0+ | ORM |
| Alembic | 1.13+ | Migrations |
| Pydantic | 2.x | Validation + API schemas |
| LangGraph | 0.2+ | Agent workflow |
| LangChain Core | 0.2+ | LLM abstractions (minimal) |
| Anthropic SDK | 0.30+ | Claude API client |
| PyMuPDF (fitz) | 1.24+ | Narrative PDF text extraction |
| pdfplumber | 0.11+ | Table-aware lab report & structured PDF extraction |
| Pytesseract | 0.3+ | OCR for scanned documents |
| Pillow | 10.x | Image preprocessing (grayscale, threshold, deskew) |
| python-dotenv | 1.x | Environment config |
| python-multipart | 0.x | File upload handling |
| fpdf2 | 2.x | PDF export generation |
| Poetry | 1.8+ | Dependency management |
| Ruff | 0.5+ | Linting + formatting |
| Pytest | 8.x | Testing |

### Explicitly NOT Using (MVP)

| Technology | Reason |
|---|---|
| Electron | Web-first. Desktop via Tauri in future phase. |
| LangChain (full) | Too heavy. LangGraph + Anthropic SDK directly. |
| Redis / Celery | Not needed single-user dev. Add for prod multi-user. |
| Docker (dev) | `make dev` runs natively. Docker for prod deploy only. |
| ChromaDB / FAISS | No vector search needed MVP. |

---

## Database

### Development
- **SQLite 3** — file: `./data/cardio.db`, WAL mode, JSON1 extension

### Production
- **PostgreSQL 16+** — full JSONB, managed instance

### Contract
```python
# Only difference:
# Dev:  DATABASE_URL=sqlite:///./data/cardio.db
# Prod: DATABASE_URL=postgresql+asyncpg://user:pass@host/db
```

---

## LLM Layer

| Setting | Value |
|---|---|
| Primary | Claude Sonnet (claude-sonnet-4-6) via Anthropic SDK |
| Temperature | 0.1 (extraction), 0.3 (summary) |
| Cost estimate | ~$0.06 per discharge summary |
| Fallback | Ollama llama3.1:8b (optional, 20-30% quality drop) |

---

## Serving Strategy

### Development
```
Vite dev server (:5173) → proxy /api/* → FastAPI (:8000)
```

### Production (Single Container)
```
FastAPI serves:
  /api/*          → API routes
  /*              → React static build (from /frontend/dist/)
  /assets/*       → Static assets
```

```python
# main.py — production static serving
if settings.SERVE_STATIC:
    app.mount("/", StaticFiles(directory="static", html=True))
```

### Production (Split — Scale Phase)
```
CDN/Nginx → React static
API Gateway → FastAPI containers (auto-scaled)
```

---

## Folder Structure (Monorepo)

```
/cardio-discharge-agent
│
├── /backend
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app + optional static serving
│   │   ├── config.py                  # Environment-aware settings
│   │   ├── config/
│   │   │   ├── __init__.py
│   │   │   └── lab_reference.py       # Standard lab mapping, units & panels
│   │   ├── database.py                # SQLAlchemy engine + session
│   │   ├── dependencies.py            # FastAPI DI
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── patients.py
│   │   │   ├── encounters.py
│   │   │   ├── documents.py           # Upload, diagnostic, re-extract
│   │   │   ├── summaries.py
│   │   │   ├── medications.py
│   │   │   ├── timeline.py
│   │   │   └── audit.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── patient_service.py
│   │   │   ├── document_service.py    # Dual parser (pdfplumber + fitz + OCR)
│   │   │   ├── examination_service.py
│   │   │   ├── summary_service.py
│   │   │   ├── medication_service.py
│   │   │   ├── timeline_service.py
│   │   │   ├── audit_service.py
│   │   │   └── pdf_export_service.py
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── patient_repo.py
│   │   │   ├── encounter_repo.py
│   │   │   ├── document_repo.py
│   │   │   ├── extracted_data_repo.py
│   │   │   ├── medication_repo.py
│   │   │   └── audit_repo.py
│   │   └── models/
│   │       ├── __init__.py
│   │       ├── db.py                  # SQLAlchemy ORM
│   │       └── schemas.py             # Pydantic schemas
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── nodes/
│   │   │   ├── node_01_pii_strip.py
│   │   │   ├── node_02_classify.py
│   │   │   ├── node_03_extract.py
│   │   │   ├── node_03_5_validate.py  # Deterministic lab validation
│   │   │   ├── node_04_reconcile.py
│   │   │   ├── node_05_timeline.py
│   │   │   ├── node_06_risk_scores.py
│   │   │   ├── node_07_summarize.py
│   │   │   ├── node_08_evidence.py
│   │   │   ├── node_09_quality_check.py # Hallucination detector
│   │   │   └── node_10_pii_reinsert.py
│   │   ├── workflows/
│   │   │   ├── discharge_workflow.py  # Conditional routing & state checks
│   │   │   └── state.py
│   │   └── prompts/
│   │       ├── classify_document.py
│   │       ├── extract_clinical.py    # Grounded generic fallback
│   │       ├── extract_lab_report.py  # Specialized lab extractor
│   │       ├── extract_echo_report.py
│   │       ├── extract_cath_report.py
│   │       ├── extract_discharge_summary.py
│   │       ├── extract_prescription.py
│   │       ├── extract_progress_note.py
│   │       ├── extract_operative_note.py
│   │       ├── extract_referral.py
│   │       ├── extract_imaging.py
│   │       ├── extract_ecg_text.py
│   │       └── generate_summary.py    # Zero-hallucination summary prompt
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml
│   └── .env.example
│
├── /frontend
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── index.css
│   │   ├── components/
│   │   │   ├── ui/                    # shadcn primitives
│   │   │   ├── layout/
│   │   │   │   ├── AppShell.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   └── Header.tsx
│   │   │   ├── patient/
│   │   │   │   ├── PatientSearch.tsx
│   │   │   │   ├── PatientCard.tsx
│   │   │   │   └── PatientHeader.tsx
│   │   │   ├── documents/
│   │   │   │   ├── UploadZone.tsx
│   │   │   │   ├── DocumentList.tsx
│   │   │   │   └── ExtractionStatus.tsx
│   │   │   ├── summary/
│   │   │   │   ├── SummaryView.tsx
│   │   │   │   ├── SectionEditor.tsx
│   │   │   │   ├── SectionRenderer.tsx
│   │   │   │   ├── EvidencePopover.tsx
│   │   │   │   ├── VerifyFlag.tsx
│   │   │   │   └── ApprovalBar.tsx
│   │   │   ├── timeline/
│   │   │   │   ├── TimelineView.tsx
│   │   │   │   └── TimelineEvent.tsx
│   │   │   ├── medications/
│   │   │   │   ├── MedTable.tsx
│   │   │   │   ├── MedDiff.tsx
│   │   │   │   └── MedStatusBadge.tsx
│   │   │   ├── compare/
│   │   │   │   ├── CompareLayout.tsx
│   │   │   │   └── DiffHighlighter.tsx
│   │   │   └── audit/
│   │   │       ├── AuditLog.tsx
│   │   │       └── AuditDetail.tsx
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── PatientDetailPage.tsx
│   │   │   ├── CompareVisitsPage.tsx
│   │   │   └── AuditPage.tsx
│   │   ├── stores/
│   │   │   ├── patientStore.ts
│   │   │   ├── summaryStore.ts
│   │   │   ├── uiStore.ts
│   │   │   └── authStore.ts
│   │   ├── hooks/
│   │   │   ├── usePatients.ts
│   │   │   ├── useEncounter.ts
│   │   │   ├── useDocuments.ts
│   │   │   ├── useSummary.ts
│   │   │   ├── useMedications.ts
│   │   │   ├── useTimeline.ts
│   │   │   └── useAudit.ts
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── types/
│   │   │   ├── patient.ts
│   │   │   ├── encounter.ts
│   │   │   ├── document.ts
│   │   │   ├── extraction.ts
│   │   │   ├── summary.ts
│   │   │   ├── medication.ts
│   │   │   ├── timeline.ts
│   │   │   └── audit.ts
│   │   └── lib/
│   │       ├── utils.ts
│   │       └── constants.ts
│   ├── public/
│   ├── index.html
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── package.json
│
├── /data                              # gitignored
│   ├── cardio.db
│   ├── documents/
│   └── exports/
│
├── /scripts
│   ├── start-dev.sh                   # Backend + frontend concurrent
│   ├── build-prod.sh                  # Build React + copy to backend/static
│   ├── reset-db.sh
│   └── seed-demo.sh
│
├── /eval
│   ├── ground_truth/
│   ├── run_eval.py
│   └── eval_report.md
│
├── /docs                              # These spec files
│
├── .env.example
├── .env.local                         # gitignored
├── .gitignore
├── docker-compose.yml                 # Production deployment
├── Dockerfile                         # Single container: FastAPI + React build
├── Makefile
├── CLAUDE.md
└── README.md
```

### What Was Removed (vs v1)

```diff
- /electron/
-   main.ts
-   preload.ts
-   splash.html
-   electron-builder.yml
- /scripts/package.sh              # No desktop packaging needed

+ Dockerfile                       # Single container for prod
+ /scripts/build-prod.sh           # Build React → backend/static/
```


---

## v3.1–v3.2 Additions: Bounded Contexts, Static Demo Adapter & React Lock

**Backend packages (`backend/app/`)**: `clinical_workspace/`, `clinical_intelligence/`, `verification/`, `imports/` (see system architecture §9).

**Frontend additions (`frontend/src/`)**:
- `components/clinical-intelligence/` — upload, extracted-info workspace, daily assessment, review queue, factuality view
- `components/patient360/` — longitudinal trends panel, workspace modals
- `services/staticDemoAdapter.ts` — browser-local synthetic fallback for static hosting (ADR 0001)
- `recharts ^2.13.0` — dated numeric trend charts

**React version lock**: React is pinned at `18.3.1`. It matches the peer ranges of `recharts ^2.13.0` and `@tanstack/react-table ^8.20.5`. Upgrading to React 19 requires bumping those libraries first and is tracked as future work.
