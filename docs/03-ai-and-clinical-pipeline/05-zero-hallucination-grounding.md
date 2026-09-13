# AI Framework & Multi-Layer Architecture

> **Status:** FINALIZED — v2.5  
> **Document Purpose:** Complete architectural breakdown of all AI frameworks, LLM providers, deterministic rule engines, and multi-layer orchestration mechanisms used in the Cardio Summary Agent system.

---

## 1. High-Level AI Architecture Overview

The Cardio Summary Agent uses a **hybrid multi-layer AI architecture** combining **graph-based state orchestration**, **multi-model LLM inference**, **pre-LLM document & OCR preprocessing**, and **deterministic zero-token clinical safety guardrails**.

```mermaid
flowchart TD
    subgraph L1 [Layer 1: Orchestration & State Management]
        LG[LangGraph 0.2+ StateGraph]
        State[DischargeWorkflowState / ConsultationState]
    end

    subgraph L2 [Layer 2: LLM Abstraction & Structured Validation]
        LC[LangChain Core 0.2+]
        Pydantic[Pydantic v2 Schema Enforcement]
        ZeroH[Zero-Hallucination Grounding Prompt Layer]
    end

    subgraph L3 [Layer 3: Foundational LLM Providers]
        Claude[Primary: Anthropic Claude 3.5 Sonnet]
        Gemini[Fast/Vision: Google Gemini 1.5/2.5 Flash]
        Ollama[Offline Fallback: Local Ollama Llama 3/3.1]
    end

    subgraph L4 [Layer 4: Pre-LLM Document & Vision Extraction]
        Plumber[pdfplumber 0.11+ Table Parser]
        Fitz[PyMuPDF 1.24+ Text Extractor]
        OCR[Pytesseract 0.3+ / Pillow Preprocessing]
    end

    subgraph L5 [Layer 5: Deterministic 0-Token Clinical Rule Engine]
        PII[Safe PII Redactor & Restorer]
        LabRef[Lab Reference Matrix LOINC]
        HospDet[Hospital Source Detector 50+ Providers]
        CatMap[Data Category Auto-Mapping Registry]
        Alerts[Cardiology Clinical Alert Engine]
    end

    L4 --> L5
    L5 --> L1
    L1 --> L2
    L2 --> L3
    L3 --> L2
    L2 --> L5
    L5 --> L1
```

---

## 2. Multi-Layer Detailed Breakdown

### Layer 1: Workflow Orchestration & State Machine
* **Primary Framework:** `LangGraph 0.2+` (`StateGraph`)
* **Purpose:** Ensures deterministic execution, strict node-by-node assertions, and prevents runaway autonomous loops.
* **State Contracts:**
  - `DischargeWorkflowState` (Inpatient 10-node pipeline)
  - `ConsultationWorkflowState` (Outpatient 10-section external records pipeline)
* **Key Benefits:**
  - Full traceability and replayability for medical audits.
  - Granular error boundary isolation (if one node fails, previous state is safely checkpointed).
  - Explicit branching between Inpatient Discharge vs. Outpatient Consultation flows.

---

### Layer 2: LLM Abstraction & Structured Validation
* **Primary Frameworks:** `LangChain Core 0.2+`, `Pydantic 2.x`
* **Purpose:** Guarantee type-safe schema adherence and eliminate JSON parsing failures.
* **Mechanism:**
  - Uses `with_structured_output(PydanticSchema)` to bind response schemas at the API level.
  - Every clinical entity (e.g. `ExtractedLabResult`, `MedicationItem`, `TimelineEvent`, `SummaryOutput`) is validated against strict Pydantic models in `docs/DATA_MODELS.md`.
  - Rejects malformed or speculative outputs before they can touch the database.

---

### Layer 3: Multi-Model Foundational LLM Strategy
The system employs a tiered routing strategy based on task complexity and deployment environment:

| Provider / Model | SDK / Framework | Role & Scope | Why Chosen |
| :--- | :--- | :--- | :--- |
| **Anthropic Claude 3.5 Sonnet** (`claude-sonnet-4-6`) | `anthropic` (Python SDK 0.30+) | **Primary Clinical Reasoning Engine**<br>• Node 3 (Clinical Entity Extraction)<br>• Node 4 (Medication Reconciliation)<br>• Node 7 (Summary Synthesis) | Highest clinical accuracy, zero hallucination compliance, superior nuance in parsing complex Indian discharge summaries. |
| **Google Gemini 1.5 Flash / 2.5 Flash** | `google-genai` / `langchain-google-genai` | **Fast Triage & Multimodal Vision**<br>• Node 2 (Document Classifier)<br>• Image/Scanned Document extraction | 1M+ token context window, ultra-fast TTFT (Time To First Token), low cost for high-throughput classification. |
| **Local Ollama Llama 3 / 3.1 8B** | `ollama` / `langchain-ollama` | **Offline / Air-Gapped Fallback**<br>• On-prem hospital deployment<br>• Zero-data-exfiltration environments | Runs 100% locally on standard hospital workstations/servers without requiring internet connectivity. |

---

### Layer 4: Pre-LLM Document Ingestion & Vision OCR
* **Frameworks:** `pdfplumber 0.11+`, `PyMuPDF (fitz) 1.24+`, `Pytesseract 0.3+`, `Pillow 10.x`
* **Problem Solved:** Indian hospital reports frequently have complex multi-column layouts and tabular lab values. Standard naive text extractors jumble rows and columns.
* **Pipeline Workflow:**
  1. **Dual-Engine Extraction:** Text is extracted simultaneously via `PyMuPDF` (for fast linear narrative) and `pdfplumber` (for grid-aware table bounding boxes).
  2. **Image Preprocessing:** Scanned pages are passed through Pillow for grayscale conversion, adaptive threshold binarization, and deskewing before OCR.
  3. **Stream Reconstruction:** Table rows are converted into clean markdown tables with explicit column headers before being passed to LLM prompts.

---

### Layer 5: Deterministic 0-Token Clinical Rules Engine
* **Technology:** Custom Python modules (`backend/app/config/`, `backend/app/services/`)
* **Architecture Principle:** **Never spend LLM tokens on problems that can be solved deterministically with 100% precision.**
* **7 out of 10 nodes** run without consuming any LLM tokens:

```
┌────────────┬───────────────────────────────────┬──────────────┬───────────────────────────────────────────────┐
│ Node / Svc │ Module / File                     │ Token Cost   │ Functionality                                 │
├────────────┼───────────────────────────────────┼──────────────┼───────────────────────────────────────────────┤
│ Node 1     │ PII Stripper                      │ 0 tokens     │ Regex + token hashing for Indian identifiers  │
│ Node 3.5   │ backend/app/config/lab_reference  │ 0 tokens     │ LOINC reference range validator & unit check  │
│ Hospital   │ backend/app/services/hospital_det │ 0 tokens     │ 50+ Indian hospital chain header detection    │
│ Mapping    │ backend/app/config/data_category  │ 0 tokens     │ Auto-maps extractions to UI summary cards     │
│ Node 8     │ Evidence Linker                   │ 0 tokens     │ Exact string citation & page grounding        │
│ Node 9     │ Quality & Clinical Alerts Matrix  │ 0 tokens     │ LVEF <= 35%, Creatinine > 2.0, drug checks    │
│ Node 10    │ PII Re-inserter                   │ 0 tokens     │ Inverse token hydration for doctor sign-off   │
└────────────┴───────────────────────────────────┴──────────────┴───────────────────────────────────────────────┘
```

---

## 3. Node-by-Node Framework & Model Mapping

### Inpatient Discharge Workflow

```
[Raw Document + Patient MRN]
       │
       ▼
[Node 1: PII Stripper] ─────────────► Framework: Regex Engine (0 Tokens)
       │
       ▼
[Node 2: Document Classifier] ──────► Framework: Gemini 1.5 Flash / Fast LLM
       │
       ├───────────────────────────────┬───────────────────────────────┐
       ▼                               ▼                               ▼
[Lab Report Prompt]            [Echo/Cath Prompt]             [Prescription Prompt]
(Claude 3.5 Sonnet)            (Claude 3.5 Sonnet)            (Claude 3.5 Sonnet)
       │                               │                               │
       ▼                               │                               │
[Node 3.5: Lab Range Validator]        │                               │
(Deterministic LOINC Rules - 0 Tokens) │                               │
       │                               │                               │
       └───────────────────────────────┴───────────────────────────────┘
                                       │
                                       ▼
[Node 4: Medication Reconciliation] ─► Framework: Claude 3.5 Sonnet (Reconciliation logic)
                                       │
                                       ▼
[Node 5: Timeline Builder] ──────────► Framework: Deterministic Date Parser (0 Tokens)
                                       │
                                       ▼
[Node 7: Summary Generator] ─────────► Framework: Claude 3.5 Sonnet (Zero-Hallucination prompt)
                                       │
                                       ▼
[Node 8: Evidence Grounding Linker] ─► Framework: String Matching & Source Span Indexer (0 Tokens)
                                       │
                                       ▼
[Node 9: Clinical Quality & Alerts] ─► Framework: Cardiology Matrix Rule Engine (0 Tokens)
                                       │
                                       ▼
[Node 10: PII Hydration] ────────────► Framework: Inverse Demographics Tokenizer (0 Tokens)
                                       │
                                       ▼
[Final Output: Structured Summary + Priority Cards + Grounded Citations]
```

---

## 4. Zero-Hallucination Guardrails & Auditability

1. **Strict Text Grounding:** Summary prompts strictly forbid extrapolating unmentioned clinical history. If an ejection fraction is omitted from source documents, the agent leaves it as `Not Documented` rather than guessing.
2. **Deterministic Lab Bounds:** A value like `Potassium = 6.2 mmol/L` is classified as `CRITICAL HIGH` via hardcoded biochemical ranges (`lab_reference.py`), preventing LLM misclassification.
3. **Audit Trail & Diff Engine:** Every doctor edit to an AI-generated summary is tracked in `audit_logs` with before/after diffs, user ID, timestamp, and rationale.
4. **Token Telemetry & Diagnostic Inspection:** Real-time token usage, execution latency, and pipeline logs are exposed via `GET /documents/{id}/diagnostic` and the frontend UI inspection drawer.
