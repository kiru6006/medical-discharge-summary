# Cardiology Discharge Summary & HIS Patient 360° Agent — Project Instructions

> **Document Version:** 3.2
> **Status:** Active Demo & Clinical Research Platform (v3.1 Clinical Document Intelligence + Factuality Verification + v3.2 HIS IPD/OPD & Patient 360° Workspace)

## Project Overview
Full-stack clinical workspace (React 18 + TypeScript + FastAPI + SQLAlchemy 2.0 + LangGraph) combining:
1. **HIS Workspace & Patient 360° (`v3.2`):** Clinician session auth (`7` seeded demo accounts), object-level `403` CareTeam isolation, duplicate-guarded atomic registration, guarded OPD/IPD state transitions & OPD→IPD conversion, 31-category Patient 360° view, immutable versioned clinical notes, and provenance-tracked dataset imports (UCI Heart, Synthea, FHIR R4).
2. **Clinical Document Intelligence & Factuality Verification (`v3.1`):** Multiformat ingestion (PDF, DOCX, XLSX, CSV, TXT, HTML, RTF, OCR), patient-mismatch quarantine, A–W clinical extraction, physician review queue, atomic claim verification, and blind research benchmark experiments.
3. **Static GitHub Pages Demo Fallback:** `staticDemoAdapter.ts` handles `*.github.io` / `405` with a persistent `SYNTHETIC STATIC DEMO MODE` banner (see `docs/adr/0001-static-demo-fallback-for-github-pages.md`).

## Canonical Documentation Index (`docs/`)
Read [docs/README.md](docs/README.md) and [docs/00-onboarding/README.md](docs/00-onboarding/README.md) before modifying any layer:
- `docs/01-product-requirements/` — BRD, FRs, Use Cases, NFRs, Document Intelligence PRD, Patient Registration, IPD/OPD Workflows, Physician Dashboard, Patient 360° (31 Categories)
- `docs/02-system-architecture/` — System Architecture (bounded contexts), Tech Stack (React `18.3.1` lock), Data Models (Alembic `5a9b3c4d5e6f` & `6b1c2d3e4f5a`), Complete REST API Spec
- `docs/03-ai-and-clinical-pipeline/` — LangGraph orchestration, OCR/parsing, extraction prompts, timeline/diff, zero-hallucination grounding, encounter-level verification, error evaluation, research scope
- `docs/04-governance-and-frontend/` — UI/UX design system, security/PII, audit trail, testing strategy, physician access control, 74-test scenario matrix, implementation status
- `docs/05-data-and-datasets/` — Dataset catalog, UCI/Synthea/FHIR import mapping & codebook safety, provenance policy, synthetic demo seed
- `docs/adr/` — Architecture Decision Records (`0001`–`0003`)

## Tech Stack (Locked)
- **Frontend:** React `18.3.1` (pinned for `recharts ^2.13.0` & `@tanstack/react-table ^8.20.5`), TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand
- **Backend:** FastAPI, Python 3.11+, SQLAlchemy 2.0, Pydantic v2, Alembic
- **AI & Parsing:** LangGraph, Anthropic / Gemini SDKs, `pdfplumber`, `PyMuPDF`, `Pillow/Tesseract`, stdlib OOXML zip-safe parsers
- **DB:** SQLite (dev) → PostgreSQL (prod)

## Non-Negotiable Clinical & Integrity Invariants
1. **Zero Fabrication:** Never invent diagnoses, dates, LVEF, medications, or glucose numbers from missing data or dataset codes (`thal` ≠ hematologic thalassemia; empty categories strictly show `"No information documented for the selected encounter."`).
2. **Immutability:** Layer 1 raw documents/spans, Layer 2 extracted `ClinicalFact` originals, and finalized `ClinicalNoteEntry` versions are never mutated in place.
3. **State-Machine Guards:** Terminal encounters (`DISCHARGED`, `CONVERTED_TO_IPD`, `CANCELLED`) reject duplicate discharge, duplicate conversion, or post-conversion edits with HTTP `409 Conflict`.
4. **Research Separation:** Synthetic demo records (`data_source = "SYNTHETIC"`) are excluded from benchmark experiments when `configuration_json.exclude_synthetic = true`.

## Verification Commands
```bash
# Backend tests (74 tests)
cd backend && .venv/bin/pytest tests/ -q

# Frontend typecheck & production build
cd frontend && npm run build
```
