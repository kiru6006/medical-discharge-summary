# Cardiology Discharge Summary Agent — Claude Code Project Instructions

> **Document Version:** 2.5
> **Last Updated:** 2026-09-12
> **Status:** FINALIZED (v2.4 Integrity & Grounding + v2.5 Category Mapping, Hospital Detection & Doctor Confirmation Gate)

## Project Overview
Web application (React + FastAPI) helping cardiologists generate, review, and approve AI-powered discharge summaries and outpatient consultation summaries. Local dev runs in browser. Production deploys as single container.

## Read These Specs Before Any Code Generation
All specs in `/docs/`:
- `ARCHITECTURE.md` — System architecture, deployment, security, ADRs, use cases (UC-01 to UC-14), latency targets, dual parser strategy, doctor confirmation gate
- `TECH_STACK.md` — Exact versions, folder structure, dependencies (including `pdfplumber 0.11+`, `data_category_mapping.py`)
- `DATA_MODELS.md` — SQLAlchemy models, Pydantic schemas, Indian medical data, `lab_reference.py`, `data_category_mapping.py`, `SystemConfig`, `ExtractedData` acceptance fields, `Document` hospital fields
- `API_SPEC.md` — All REST endpoints with contracts, diagnostics, `/accept-extraction`, `/category-completeness`, `/set-hospital`, `/system/config`, `/patients/:mrn/hospitals`
- `AGENT_SPEC.md` — LangGraph workflow, strict grounding rules, 10 specialized prompts, hospital name detection, Node 7 category-grouped prompt feeds, Node 3.5 validation, Node 9 hallucination checks
- `AI_FRAMEWORK_LAYERS.md` — Full breakdown of AI frameworks (LangGraph, LangChain, Claude, Gemini, Ollama), multi-layer orchestration, and 0-token deterministic engines
- `UI_SPEC.md` — React components, Priority Summary Cards, Extraction Review modal, Category Completeness dashboard, hospital source badges & popover, Settings home hospital config
- `PROJECT_PLAN.md` — Day-by-day execution with quality gates, category mapping & hospital detection milestones

**Always read relevant spec before generating code for that layer.**

## Tech Stack (Locked)
- Frontend: React 18 + TypeScript + Vite + Tailwind + shadcn/ui
- State: Zustand + TanStack Query
- Tables: TanStack Table
- Backend: FastAPI + SQLAlchemy 2.0 + Pydantic v2
- Agent: LangGraph + Anthropic SDK (Claude Sonnet) / Google Gemini SDK
- Parsing: `pdfplumber` (tables/labs) + `PyMuPDF` (text) + `Pillow/Tesseract` (OCR)
- DB: SQLite (dev) → PostgreSQL (prod) via SQLAlchemy
- No Electron. No Docker for dev. Web-first.

## Critical Pipeline Rules (v2.4 / v2.5)
- **ZERO HALLUCINATION RULE:** The LLM must NEVER generate medical content from training data. All extraction and summary generation must be strictly grounded in verified document text. If no text is extracted, the system must fail clearly with an actionable diagnostic reason, not hallucinate.
- **Doctor Confirmation Gate:** Extracted data must be ACCEPTED by doctor before it feeds into summary generation.
- **Category Auto-Mapping:** Data is grouped by target category using the mapping config (`/backend/app/config/data_category_mapping.py`). Summary generation prompt receives category-grouped data, NOT a flat dump.
- **Hospital Source Tagging:** Every data point and document is tagged with its source hospital (`source_hospital_name`, `is_external`).
- **Extraction Verification Gate:** Before any LLM call, extracted text must be verified ($>50$ chars, $\ge 3$ medical terms). If verification fails, `extraction_status="failed"` and summary generation is blocked.
- **Type-Specific Prompts:** Document type determines which extractor prompt is used (10 specialized prompt files exist, with generic fallback).
- **Deterministic Lab Validation (Node 3.5):** Compares numbers against sanity ranges, fixes missing OCR decimals, and flags discrepancies.

---

## NEW in v2.5 — Category Mapping + Hospital Source

1. **Document-to-Category Auto-Mapping System:** Explicit registry in `data_category_mapping.py` routing extracted types (`echo_finding`, `cath_finding`, `lab_result`, `medication`, `procedure`, `diagnosis`) to target summary cards (`key_imaging`, `procedures`, `medications`, `lab_summary`, `critical_labs`, etc.).
2. **Doctor Confirmation Permission Gate:** Review modal immediately after upload allowing doctors to accept, modify, or reject extracted items. Only `accepted` data feeds Node 7 summary generation.
3. **Automated Hospital Source Detection:** Header scanner matching Indian hospital chains & cities, tagging documents as external/home hospital, with full doctor override support (`POST /documents/:id/set-hospital`).
4. **Category Completeness Dashboard:** Visual readiness banner above summary generation displaying found/partial/missing card categories and hospital provenance.
5. **System Home Hospital Configuration:** Configurable default hospital facility (`GET/PATCH /system/config`) with hospital history queries (`GET /patients/:mrn/hospitals`).

