# Cardiology Discharge Summary Agent — Claude Code Project Instructions

> **Document Version:** 2.4
> **Last Updated:** 2026-09-12
> **Status:** FINALIZED (v2.3 Lab Report Pipeline + v2.4 Pipeline Integrity & LLM Grounding)

## Project Overview
Web application (React + FastAPI) helping cardiologists generate, review, and approve AI-powered discharge summaries and outpatient consultation summaries. Local dev runs in browser. Production deploys as single container.

## Read These Specs Before Any Code Generation
All specs in `/docs/`:
- `ARCHITECTURE.md` — System architecture, deployment, security, ADRs, use cases (UC-01 to UC-14), latency targets, dual parser strategy
- `TECH_STACK.md` — Exact versions, folder structure, dependencies (including `pdfplumber 0.11+`)
- `DATA_MODELS.md` — SQLAlchemy models, Pydantic schemas, Indian medical data, `lab_reference.py` config, `structured_tables`
- `API_SPEC.md` — All REST endpoints with contracts, diagnostics (`/diagnostic`, `/pipeline-status`), table patch payloads, flag verification
- `AGENT_SPEC.md` — LangGraph workflow, strict grounding rules, 10 specialized prompt templates, Node 3.5 validation, Node 9 hallucination checks
- `UI_SPEC.md` — React components, Priority Summary Cards, visual range bars, extraction status pills, summary generation blockers
- `PROJECT_PLAN.md` — Day-by-day execution with quality gates and pipeline hardening buffer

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

## Critical Pipeline Rules (v2.3 / v2.4)
- **ZERO HALLUCINATION RULE:** The LLM must NEVER generate medical content from training data. All extraction and summary generation must be strictly grounded in verified document text. If no text is extracted, the system must fail clearly with an actionable diagnostic reason, not hallucinate.
- **Extraction Verification Gate:** Before any LLM call, extracted text must be verified ($>50$ chars, $\ge 3$ medical terms). If verification fails, `extraction_status="failed"` and summary generation is blocked.
- **Type-Specific Prompts:** Document type determines which extractor prompt is used (10 specialized prompt files exist, with generic fallback).
- **Dual PDF Parsers:** `pdfplumber` extracts table matrices for lab reports; `PyMuPDF` extracts narrative flow.
- **Deterministic Lab Validation (Node 3.5):** Compares numbers against sanity ranges, fixes missing OCR decimals, and flags discrepancies.

---

## NEW in v2.3 & v2.4: Lab Pipeline & Pipeline Integrity Hardening

1. **Table-Aware Lab Parsing & Mapping:** Uses `pdfplumber` and `lab_reference.py` (`TEST_NAME_MAP`, `UNIT_NORMALIZATION`, `STANDARD_REFERENCE_RANGES`, `CARDIOLOGY_EXPECTED_PANELS`).
2. **Node 3.5 Lab Validation & Range Sanity:** Flags `POSSIBLE_EXTRACTION_ERROR` if numbers fall outside physiological limits and populates `missing_expected_tests`.
3. **Strict Grounding & State Verifications:** Mandatory `GROUNDING RULES` prefix on all prompts; Node 9 cross-verifies claims and flags hallucinations.
4. **Diagnostic & Recovery Endpoints:** `GET /documents/:id/diagnostic`, `GET /encounters/:id/pipeline-status`, `POST /documents/:id/re-extract`, and `GET /encounters/:id/lab-summary`.
5. **UI Extraction Telemetry & Blocker:** Visual indicator pills on documents, summary button disabled when 0 documents succeeded, and category-grouped lab card with visual reference range bars.

