# Research Architecture Gap Analysis: AI-Generated Longitudinal Cardiology Summary Hallucination Detection & Factuality Verification

> **Document Version:** 1.0 — Phase 0 Repository & Architectural Audit  
> **Date:** September 16, 2026  
> **Role:** Senior AI Architect + Principal AI/ML Engineer + Research Engineer  
> **Status:** AUDIT COMPLETE — AWAITING USER / ADVISOR APPROVAL

---

## 1. Executive Summary & The Core Research Shift

The project orientation has formally transitioned from a **clinical summary generation product** to a **research-grade hallucination detection and factuality verification framework**.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                   CORE PARADIGM SHIFT                                  │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  PREVIOUS FOCUS:                                                                       │
│  "Generate high-quality cardiology summaries and aspire to zero hallucination."        │
│                                                                                        │
│  UPDATED RESEARCH CORE:                                                                │
│  "The existing summary generator is now the SOURCE OBJECT UNDER EVALUATION.            │
│   The research contribution is an INDEPENDENT, EVIDENCE-GROUNDED CLAIM-LEVEL           │
│   VERIFICATION ENGINE that detects, classifies, and quantifies hallucinations,         │
│   contradictions, temporal errors, and clinical omissions without circular trust."      │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Existing Repository Functionality Audit

| Component / Layer | Current Implementation in Repository | Architectural Status |
| :--- | :--- | :---: |
| **Frontend UI** | React 18 + TypeScript + Vite + Tailwind + shadcn/ui. Views: Dashboard, Patient Dossier, Registration, Document Manager, Summary Viewer with Priority Lanes (High/Medium/Standard), Timeline View, Medication Table, Audit Log Diff Viewer, Extraction Review Modal, Category Completeness Dashboard. | **Healthy & Working** |
| **Backend API** | FastAPI + Uvicorn + SQLAlchemy 2.0 + Pydantic v2 + SQLite/PostgreSQL. Clean route/service/repository separation. | **Healthy & Working** |
| **Document Processing** | Dual-engine ingestion (`pdfplumber 0.11+` for tables, `PyMuPDF 1.24+` for text, `Pillow/Tesseract` for OCR). Pre-LLM verification gate ($>50$ chars, $\ge 3$ clinical terms). | **Healthy & Working** |
| **Clinical Extraction** | 10 specialized extraction prompt templates + Node 3.5 deterministic LOINC sanity validator. | **Healthy & Working** |
| **Summary Generation** | LangGraph 10-node state machine generating structured discharge and consultation summaries. | **Working as Source System** |
| **Doctor Review & Gate** | Doctor confirmation gate (`POST /documents/:id/accept-extraction`), category auto-mapping registry, hospital source detector (50+ Indian providers). | **Healthy & Working** |
| **Testing Baseline** | 28 automated pytest integration/unit suites passing. LLM Grounding Eval test harness in place. | **Passing (28/28)** |

---

## 3. Reusable Components for the Research Core

The existing architecture provides substantial, high-value building blocks that can be directly leveraged without rebuilding:

1. **Authoritative Source Document Store (`data/documents/`, `DocumentRepository`):** Provides the uncorrupted raw text, bounding box coordinates, and page metadata required for independent evidence retrieval.
2. **Deterministic Lab Bounds Engine (`lab_reference.py`):** Reusable as Level 1 deterministic numerical sanity verification for claims involving biochemical values.
3. **Hospital & Provider Matcher (`hospital_detector.py`):** Reusable for entity hallucination checks on hospital names and referring clinics.
4. **Audit Log & Diff Engine (`audit_logs`, `AuditPage.tsx`):** Reusable for logging verifier decisions, doctor review overrides, and reproducibility tracking.
5. **Multi-Model LLM Abstraction (`anthropic`, `google-genai`, `ollama`):** Reusable for Level 3 semantic verification and baseline LLM-as-judge comparison.

---

## 4. Architectural Gaps & Missing Functionality

The following table details the specific technical gaps between the existing summarization system and the target research architecture:

```
┌──────────────────────────────────────┬─────────────────────────────────────────────────────────────────────────────────┬──────────┐
│ Research Capability                  │ Current State in Repository                                                     │ Gap Level│
├──────────────────────────────────────┼─────────────────────────────────────────────────────────────────────────────────┼──────────┤
│ 1. Claim-Level Data Models           │ Summaries stored as monolithic sections. No individual claim entities.           │ CRITICAL │
│ 2. Claim Extraction Engine           │ Node 7 generates paragraphs; no atomic claim decomposition node.                │ CRITICAL │
│ 3. Independent Evidence Retrieval    │ Current evidence links are created during generation, not verified ex-post.      │ CRITICAL │
│ 4. Hybrid Verification Engine        │ No 3-tier (Deterministic -> Semantic -> LLM) verification pipeline.            │ CRITICAL │
│ 5. Hallucination Taxonomy (H1-H8)   │ Errors not classified into Unsupported, Contradicted, Numerical, Temporal, etc. │ CRITICAL │
│ 6. Temporal & Longitudinal Verifier  │ No date-graph validator for 'latest vs previous' or change direction calculus.  │ CRITICAL │
│ 7. Omission & Critical Fact Engine   │ No separate registry for detecting omitted critical cardiac facts.              │ HIGH     │
│ 8. Baseline vs Proposed Benchmark    │ No conventional LLM-judge baseline runner for statistical comparison.          │ HIGH     │
│ 9. Controlled Hallucination Dataset  │ No synthetic perturbation test harness (injected numerical/temporal errors).    │ HIGH     │
│ 10. Research Experiment Dashboard    │ Frontend lacks claim-by-claim verification inspector and experiment metrics.    │ HIGH     │
└──────────────────────────────────────┴─────────────────────────────────────────────────────────────────────────────────┴──────────┘
```

---

## 5. Architectural Risks & Failure Modes Analysis

### Risk 1: Circular Verification (The Fundamental Trap)
* **Risk:** The verifier inspects the summary against the *structured database rows* (`ExtractedData`) that were extracted by the generator. If the extractor hallucinated and stored a wrong number in the DB, the verifier will falsely confirm it as "SUPPORTED".
* **Mitigation:** The verifier must bypass `ExtractedData` and independently query raw document text streams (`Document.extracted_text`, `pdfplumber` tables, and raw page OCR).

### Risk 2: Evidence & Benchmark Leakage
* **Risk:** Test sets and gold-standard evaluation datasets share patient records used during prompt engineering or rule crafting.
* **Mitigation:** Strict 3-way dataset partitioning (`development/`, `validation/`, `test/`) and air-tight perturbation metadata isolation (the verifier never receives perturbation tags).

### Risk 3: Over-Reliance on LLM-as-Judge
* **Risk:** Using a single LLM prompt to judge "Is this summary true?" inherits LLM blind spots (hallucination confirmation bias, sensitivity to prompt phrasing).
* **Mitigation:** Tiered Hybrid Verification — 
  - **Level 1 (Deterministic Python):** Exact numerical tolerance checks ($42\% \neq 52\%$), date interval arithmetic, drug name string match.
  - **Level 2 (Semantic / NLP):** Paraphrase alignment and clinical synonym matching.
  - **Level 3 (LLM Reasoning):** Only invoked for complex clinical synthesis or ambiguous assertions.

### Risk 4: False Positives on Clinical Paraphrasing
* **Risk:** A summary stating *"Severely reduced ejection fraction"* marked as CONTRADICTED when the Echo states *"LVEF 28%"*.
* **Mitigation:** Semantic clinical synonym mapping linking qualitative medical descriptors to standard quantitative bounds ($\text{LVEF} < 35\% \equiv \text{Severe LV Dysfunction}$).

### Risk 5: Temporal Reasoning Collapse
* **Risk:** Summary claims *"LVEF improved from 42% to 55%"* when in reality the 2024 Echo was $55\%$ and 2026 Echo was $42\%$.
* **Mitigation:** Explicit Temporal Graph Engine calculating signed delta: $\Delta = V_{\text{latest}} - V_{\text{previous}}$. If $\Delta < 0$, claim of "improvement" is classified as `CONTRADICTED (H5 Temporal / Direction Error)`.

---

## 6. Categorized Implementation Roadmap

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│  MUST HAVE (Research Core — Phases 1 to 12)                                            │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  1. New Module: backend/app/verification/ (schemas, models, service, repository)       │
│  2. DB Schema Migration: SummaryClaim, ClaimEvidence, VerificationResult, Experiment   │
│  3. Claim Extraction Engine (Atomic decomposition of AI summaries)                    │
│  4. Independent Evidence Retrieval & Alignment Engine (Direct raw PDF text search)     │
│  5. 3-Tier Hybrid Claim Verifier (Deterministic -> Semantic -> LLM)                   │
│  6. H1-H8 Hallucination Taxonomy Classifier                                            │
│  7. Temporal Reasoning & Longitudinal Delta Calculator                                 │
│  8. Critical Fact Registry & Omission Detector                                         │
│  9. Baseline Verifier (Conventional LLM Judge) vs. Proposed Hybrid Verifier            │
│ 10. Research Experiment Runner & Statistical Metrics Suite (Precision, Recall, F1)     │
│ 11. Controlled Hallucination Benchmark Dataset (Synthetic injected error sets)         │
│ 12. Frontend Verification & Claim Inspector UI (Factuality Verification View)          │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  SHOULD HAVE (Reporting & Extended Rigor — Phase 13 to 14)                             │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  1. Automated LaTeX / Markdown Experiment Report Generator                             │
│  2. Confusion Matrix & Paired Statistical Significance Calculator (p-value, Cohen's d) │
│  3. Doctor Review Override Interface (Human-in-the-loop validation)                   │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  OPTIONAL (Deferred / Needs Approval)                                                  │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  1. Multi-modal bounding box visual canvas overlay (Direct PDF visual highlighting)    │
│  2. Distributed async worker queue (Celery/Redis) — Unnecessary for research MVP       │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Next Steps & Questions for Alignment

Before starting Phase 1 (Data Models & Database Migrations):

1. **Target Evaluation Benchmark Size:** Are we aiming for **30–50 controlled patient encounters** (with $\sim 300 - 500$ annotated claims) for statistical evaluation?
2. **Local vs Cloud Embedding Provider:** For Level 2 Semantic Verification, should we default to local `sentence-transformers` / `Ollama embeddings` to preserve 100% local-first offline execution, or optional OpenAI/Bedrock embeddings? (Recommendation: Local-first fallback with optional cloud adapter).
3. **Approval to Proceed:** Please review this gap analysis and confirm if we should begin **Phase 1: Research Data Models & Database Migrations**.
