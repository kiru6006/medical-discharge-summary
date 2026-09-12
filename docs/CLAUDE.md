# Cardiology Discharge Summary Agent — Claude Code Project Instructions

> **Document Version:** 2.2
> **Last Updated:** 2026-09-11
> **Status:** FINALIZED (v2.2 Priority-Based Summary Cards & Inline Edit Mode)

## Project Overview
Web application (React + FastAPI) helping cardiologists generate, review, and approve AI-powered discharge summaries and outpatient consultation summaries. Local dev runs in browser. Production deploys as single container.

## Read These Specs Before Any Code Generation
All specs in `/docs/`:
- `ARCHITECTURE.md` — System architecture, deployment, security, ADRs, use cases (UC-01 to UC-12), latency targets
- `TECH_STACK.md` — Exact versions, folder structure, dependencies
- `DATA_MODELS.md` — SQLAlchemy models, Pydantic schemas, Indian medical data, Examination findings, SummarySection priority/format fields
- `API_SPEC.md` — All REST endpoints with contracts, critical alerts, table patch payloads, flag verification
- `AGENT_SPEC.md` — LangGraph workflow, node specs, quality check priority assignment rules, prompt templates
- `UI_SPEC.md` — React components, pages, stores, query keys, Priority Summary Cards, inline editors, Critical Alerts Bar
- `PROJECT_PLAN.md` — Day-by-day execution with quality gates and card system buffer

**Always read relevant spec before generating code for that layer.**

## Tech Stack (Locked)
- Frontend: React 18 + TypeScript + Vite + Tailwind + shadcn/ui
- State: Zustand + TanStack Query
- Tables: TanStack Table
- Backend: FastAPI + SQLAlchemy 2.0 + Pydantic v2
- Agent: LangGraph + Anthropic SDK (Claude Sonnet) / Google Gemini SDK
- DB: SQLite (dev) → PostgreSQL (prod) via SQLAlchemy
- No Electron. No Docker for dev. Web-first.

## Code Style
- Backend: Python 3.12+, type hints, async where beneficial
- Frontend: TypeScript strict, functional components, hooks
- Pattern: Routes → Services → Repositories (backend), Components → Hooks → API (frontend)
- Naming: snake_case (Python), camelCase (TS), PascalCase (components)

## Key Constraints
- PII stripped before LLM calls (AGENT_SPEC.md Node 1)
- Audit logs for all mutations (automatic via service layer)
- Works with SQLite + local FS only — no Docker/Redis/cloud for dev
- Environment switching via config.py only — zero code branching
- Every AI field has confidence score + evidence link
- [VERIFY] flags must be resolved before approval
- `make dev` must start entire app (frontend + backend)
- Production: FastAPI serves React build from /static/

## Indian Medical Context
- Drug brands → generics mapping (DATA_MODELS.md)
- Dates: DD/MM/YYYY
- Abbreviations: H/O, K/C/O, OD, BD, TID (full list in DATA_MODELS.md)
- Units: mg/dL, mmol/L, mm Hg

---

## NEW in v2.1: Patient Registration & External Records Intake

The v2.1 release adds support for first-time outpatient consultations and cross-hospital clinical records intake:

1. **UC-10: First-Time Patient Registration (`/patients/register`)**
   - Direct walk-in registration with auto-generated MRN (`MRN-YYYY-NNNN`).
   - Captures demographics, referring doctor/hospital, insurance details (stored as text string), and chief complaint.
   - Automatically creates both `Patient` and initial `Encounter` (`outpatient_consultation` or `inpatient`).
   - Redirects to Patient Detail page with Documents tab open to prompt immediate records intake.

2. **UC-11: External Medical Records Ingestion**
   - Ingestion of records brought by patients from OTHER healthcare facilities (past discharge summaries, cath films, echo reports, old prescriptions).
   - Document tagging with `source_hospital`, `document_date` (original record date), and `is_external=true`.
   - Feeds into longitudinal timeline with "External" badge, baseline medication history, and comorbidity profiling.

3. **UC-12: Outpatient Consultation Summary Workflow**
   - Synthesis of specialized **Consultation Summaries** combining external historical records + doctor's structured physical examination (`ExaminationFindings`: BP, HR, SpO2, BMI, cardiac murmurs, JVP, pedal edema, respiratory, general).
   - Dedicated consultation prompt template (`/agents/prompts/generate_consultation.py`) with 10 outpatient clinical sections.

---

## NEW in v2.2 — Priority Cards & Inline Edit Mode

The v2.2 release transforms the Summary tab into a priority-categorized interactive card system with inline editing:

1. **Sticky Critical Alerts Bar**: Always visible below patient header across tabs. Surfaces critical lab values (>2x upper limit), significant lab deltas, unresolved `[VERIFY]` counts, and post-ACS guideline gaps with trend indicators.
2. **Priority Summary Cards & Lanes**: Replaces flat markdown blocks with responsive 2-column card grid organized into 4 priority lanes (🔴 CRITICAL, 🟠 HIGH, 🟡 MEDIUM, 🟢 STANDARD) with sort toggles (By Priority / By Section Order). Cards with `[VERIFY]` flags auto-promote to CRITICAL.
3. **Interactive Inline Edit Mode**: Clicking any card expands it inline for editing while dimming sibling cards. Supports type-specific editors (Text, MedTable with status/frequency dropdowns and stopped separator, LabTable, ImagingForm, ProcedureForm), collapsible inline evidence snippets, and one-click `[VERIFY]` flag resolution.

