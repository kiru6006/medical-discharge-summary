# AI Agents, Workflows & Machine Learning Algorithms Specification

> **Document ID:** DOC-03-AGENTS-WORKFLOWS-ML  
> **Status:** FINALIZED — v2.5  
> **Target Audience:** Solution Architects, AI/ML Engineers, Clinical Leads, Fullstack Developers

---

## 1. Architectural Taxonomy & Multi-Layer System Overview

This system combines **Stateful Graph Orchestration (LangGraph)**, **Constrained Generative LLM Agents (Claude 3.5 / Gemini 1.5 / Ollama)**, **Computer Vision & Table OCR Engines**, and **0-Token Deterministic Clinical Algorithms**.

```mermaid
flowchart TD
    subgraph L1 [LAYER 1: WORKFLOW ORCHESTRATION & STATE GRAPHS]
        W1[Inpatient Discharge Workflow]
        W2[Outpatient Consultation Workflow]
        W3[Doctor Confirmation Gate Workflow]
        W4[Multi-Document Ingestion Pipeline]
    end

    subgraph L2 [LAYER 2: AI AGENTS & STRUCTURED LLM NODES]
        A2[Document Classifier Agent]
        A3[10x Specialized Clinical Extraction Agents]
        A4[Medication Reconciliation Agent]
        A6[Cardiology Risk Calculator Agent]
        A7[Zero-Hallucination Summary Generator Agent]
        A8[Evidence Grounding & Citation Agent]
    end

    subgraph L3 [LAYER 3: MACHINE LEARNING, NLP & COMPUTER VISION ENGINES]
        CV1[Adaptive Binarization & Deskewing Engine]
        CV2[Grid-Aware Table Boundary Segmenter]
        NLP1[Schema-Guided Constrained Decoding]
        NLP2[Fuzzy Entity Alignment & Levenshtein Matcher]
    end

    subgraph L4 [LAYER 4: DETERMINISTIC 0-TOKEN CLINICAL ALGORITHMS]
        D1[Regex PII Sanitizer & Token Replacer]
        D35[LOINC Biochemical Bounds & Decimal Shift Repair]
        D5[Temporal Date Normalization & Timeline Sorter]
        D9[Cardiology Critical Alert & GDMT Rule Matrix]
        D10[Inverse Demographics Hydration Engine]
        DDiff[Myers Line-Level Visual Diff Algorithm]
    end

    L1 --> L2
    L2 --> L3
    L3 --> L4
    L4 --> L1
```

---

## 2. Complete AI Agents Directory (By Layer & Category)

### Layer 1 & 2: Autonomous & Constrained AI Agents

```
┌───────────────────────────────────────┬───────────────────┬───────────────────────────────────────────┬──────────────┐
│ Agent Name                            │ Node / Location   │ Primary Category & AI Engine              │ Token Cost   │
├───────────────────────────────────────┼───────────────────┼───────────────────────────────────────────┼──────────────┤
│ 1. PII Sanitization Agent             │ Node 1            │ Deterministic NLP / Regex Automata        │ 0 Tokens     │
│ 2. Document Classifier Agent          │ Node 2            │ Fast LLM Triage (Gemini 1.5 Flash)        │ Low (~300)   │
│ 3. Clinical Extraction Agents (10x)   │ Node 3            │ Structured Reasoning (Claude 3.5 Sonnet)  │ Med (~1.5k)  │
│ 4. Deterministic Lab Validator        │ Node 3.5          │ Biochemical Expert Rule Engine            │ 0 Tokens     │
│ 5. Medication Reconciliation Agent    │ Node 4 / 4C       │ Clinical Reasoning (Claude 3.5 Sonnet)    │ Med (~2.0k)  │
│ 6. Timeline Synthesis Agent           │ Node 5            │ Chronological Event Parser & Sorter       │ 0 Tokens     │
│ 7. Cardiology Risk Score Agent        │ Node 6            │ Algorithmic Clinical Calculators (CHADS)  │ 0 Tokens     │
│ 8. Summary Generator Agent            │ Node 7 / 7C       │ Grounded Clinical Synthesis (Claude 3.5)  │ High (~3.5k) │
│ 9. Evidence Grounding Agent           │ Node 8 / 8C       │ Coordinate & String Exact Matcher         │ 0 Tokens     │
│ 10. Cardiology Quality & Alerts Agent │ Node 9 / 9C       │ Rule-Based Clinical Safety Matrix         │ 0 Tokens     │
│ 11. PII Hydration & Restoration Agent │ Node 10 / 10C     │ Inverse Token Map Replacer                │ 0 Tokens     │
└───────────────────────────────────────┴───────────────────┴───────────────────────────────────────────┴──────────────┘
```

---

### Detailed Agent Specifications

#### 1. Document Classifier Agent (`Node 2`)
* **Purpose:** Analyzes the raw text stream and triages the document into 1 of 10 standard clinical categories.
* **Engine:** Google Gemini 1.5 Flash / Fast Cloud LLM (`backend/agents/nodes/node_02_classify.py`).
* **Output:** One of `[lab_report, echo_report, cath_lab, ecg_report, prescription, discharge_summary, referral_letter, progress_notes, op_note, other]` with confidence score ($0.0 - 1.0$).

#### 2. Specialized Clinical Extraction Agents (`Node 3`)
* **Purpose:** Extracts fine-grained, structured clinical data strictly grounded in source text without hallucination.
* **Engine:** Anthropic Claude 3.5 Sonnet with Pydantic v2 `with_structured_output` (`backend/agents/nodes/node_03_extract.py`).
* **10 Specialized Prompt Extractors:**
  1. `extract_lab_report.py`: Extracts test names, observed values, reference intervals, units, and flags.
  2. `extract_echo_report.py`: Extracts LVEF%, RVSP/PASP, Chamber dimensions, Regional Wall Motion (RWMA), and Valvular regurgitation/stenosis.
  3. `extract_cath_report.py`: Extracts coronary anatomy lesions (LMCA, LAD, LCx, RCA, Ramus), stent dimensions ($L \times D$), and TIMI flow.
  4. `extract_ecg_text.py`: Extracts cardiac rhythm, rate, intervals (PR, QRS, QTc), ST-T segment elevation/depression.
  5. `extract_prescription.py`: Extracts brand/generic drug names, strengths, dosage frequencies, routes, and durations.
  6. `extract_discharge_summary.py`: Ingests prior hospital stays, principal diagnosis, complications, and hospital course.
  7. `extract_referral.py`: Ingests external physician names, referring clinics, and chief complaints.
  8. `extract_progress_note.py`: Extracts daily clinical progress, physical vitals trends, and physician orders.
  9. `extract_operative_note.py`: Extracts CABG graft details (LIMA-LAD, SVG), cross-clamp times, and intra-op events.
  10. `extract_clinical.py`: Generic fallback extractor for unstructured clinical text.

#### 3. Deterministic Lab Validator & Decimal Shift Repair Agent (`Node 3.5`)
* **Purpose:** Intercepts extracted lab values, repairs OCR decimal point dropping, and classifies critical out-of-range bounds.
* **Engine:** 0-Token Deterministic Rule Engine (`backend/app/config/lab_reference.py` + `backend/agents/nodes/node_03_5_validate.py`).
* **Algorithm:** Performs range bound comparison against LOINC cardiology profiles (e.g. Potassium $3.5 - 5.0\text{ mmol/L}$, Troponin-I $< 0.04\text{ ng/mL}$, Serum Creatinine $0.7 - 1.3\text{ mg/dL}$).

#### 4. Medication Reconciliation & GDMT Agent (`Node 4 / 4C`)
* **Purpose:** Synthesizes past medications, in-hospital therapy, and discharge prescriptions into a 3-way reconciliation matrix.
* **Engine:** Claude 3.5 Sonnet (`backend/agents/nodes/node_04_reconcile.py`).
* **Capabilities:** Detects discontinued medications, newly started drugs, dose modifications, and checks for **Guideline-Directed Medical Therapy (GDMT)** in Heart Failure (Quadruple Therapy: ARNI/ACEi, Beta-Blocker, MRA, SGLT2i).

#### 5. Summary Generator Agent (`Node 7 / 7C`)
* **Purpose:** Generates a publication-grade, structured cardiology discharge summary or 10-section outpatient consultation summary.
* **Engine:** Claude 3.5 Sonnet (`backend/agents/nodes/node_07_summarize.py`).
* **Grounding Constraint:** Strictly bounded to category-mapped inputs provided by the doctor-accepted confirmation gate. If a clinical parameter was not in the input documents, outputs `Not Documented`.

#### 6. Evidence Grounding & Citation Agent (`Node 8 / 8C`)
* **Purpose:** Maps every medical assertion in the generated summary back to its exact source document ID, page number, and original text snippet.
* **Engine:** Deterministic Substring & Coordinate Grounder (`backend/agents/nodes/node_08_evidence.py`).

#### 7. Cardiology Quality & Alert Matrix Agent (`Node 9 / 9C`)
* **Purpose:** Automatically scans summary data for high-risk clinical conditions and assigns them to High, Medium, or Standard priority UI lanes.
* **Engine:** 0-Token Cardiology Expert Matrix (`backend/agents/nodes/node_09_quality_check.py`).
* **Alert Triggers:** Severe LV Dysfunction ($\text{LVEF} \le 35\%$), Acute Kidney Injury ($\text{Creatinine} > 2.0\text{ mg/dL}$), Severe Hyperkalemia ($\text{K}^+ > 5.5\text{ mmol/L}$), Stent without DAPT.

---

## 3. Workflows & State Transition Graphs

### Workflow 1: Inpatient Discharge Workflow (`discharge_workflow.py`)

A strictly sequential Directed Acyclic Graph (DAG) implemented with **LangGraph StateGraph**:

```
State: DischargeWorkflowState
  │
  ├─► [Node 1: PII Stripper] ────────── (Redacts Name, Phone, National ID)
  │
  ├─► [Node 2: Classifier] ──────────── (Triages Document Type)
  │
  ├─► [Node 3: Entity Extractor] ────── (Executes Type-Specific Structured Prompt)
  │
  ├─► [Node 3.5: Lab Range Validator] ─ (Validates Biochemical Ranges & Fixes OCR Decimals)
  │
  ├─► [Node 4: Med Reconciler] ──────── (3-Way Drug Reconciliation & DAPT Verification)
  │
  ├─► [Node 5: Timeline Synthesizer] ── (Sorts Events Chronologically)
  │
  ├─► [Node 6: Risk Calculator] ─────── (Calculates CHA2DS2-VASc / TIMI Scores)
  │
  ├─► [Node 7: Summary Generator] ───── (Generates 10-Section Discharge Summary)
  │
  ├─► [Node 8: Evidence Linker] ─────── (Links Summary Sentences to Document Page Citations)
  │
  ├─► [Node 9: Quality & Alerts] ────── (Generates Critical Alerts & Priority Cards)
  │
  └─► [Node 10: PII Hydration] ──────── (Restores Patient Demographics for Doctor Sign-Off)
```

---

### Workflow 2: Outpatient Consultation Workflow

For OPD encounters (`encounter_type='outpatient_consultation'`), executes specialized consultation nodes:

```
[External Hospital Records + OPD Exam Form]
       │
       ▼
[Node 1: PII Sanitization]
       │
       ▼
[Node 2-3: Clinical Entity Extraction]
       │
       ▼
[Node 4C: Historical Medication Synthesis & Outpatient Reconciliation]
       │
       ▼
[Node 7C: Generate 10-Section Outpatient Consultation Summary]
       │
       ▼
[Node 8C: Grounding & External Document Citation Linker]
       │
       ▼
[Node 9C: Outpatient Cardiology Quality & Priority Card Classifier]
       │
       ▼
[Node 10C: PII Re-insertion]
       │
       ▼
[Output: Consultation Summary + Priority Cards + External Hospital Tagging]
```

---

### Workflow 3: Doctor Confirmation & Category Auto-Mapping Gate

```mermaid
sequenceDiagram
    autonumber
    actor Doctor
    participant UI as Frontend (React)
    participant API as FastAPI Backend
    participant CatMap as Category Mapping Engine
    participant Agent as Node 7 Summary Agent

    UI->>API: POST /documents/:id/extract
    API-->>UI: extraction_status = "extracted", acceptance_status = "pending"
    UI->>Doctor: Opens "Extraction Review Modal" (Grouped by 10 Categories)
    Doctor->>UI: Reviews & Edits Extracted Values
    Doctor->>UI: Clicks "Accept Extraction"
    UI->>API: POST /documents/:id/accept-extraction
    API->>CatMap: Maps accepted items to target UI categories
    API-->>UI: acceptance_status = "accepted", Category Completeness Updated (100%)
    Doctor->>UI: Clicks "Generate Summary"
    UI->>API: POST /encounters/:id/generate-summary
    API->>Agent: Feeds ONLY accepted & category-mapped data to Node 7 Prompt
    Agent-->>API: Grounded Summary Output
    API-->>UI: Displays Summary with Priority Cards & Citations
```

---

## 4. Machine Learning & Algorithmic Engines (Categorized)

### Category A: Computer Vision & OCR Preprocessing Algorithms

| Algorithm / Technique | Library / Framework | Purpose & Implementation |
| :--- | :--- | :--- |
| **Adaptive Binarization (Otsu's / Gaussian)** | `Pillow 10.x` | Converts low-contrast photographed medical documents into high-contrast black-and-white images before OCR. |
| **Bounding-Box Deskewing Algorithm** | `Pillow` + `Pytesseract` | Calculates text line angles via Hough transform / min-area rect and rotates image back to $0^\circ$ horizontal alignment. |
| **Grid-Aware Table Boundary Parsing** | `pdfplumber 0.11+` | Detects explicit horizontal/vertical table border coordinates in lab PDFs, segmenting cells to prevent column interleaving. |
| **Multi-Engine Stream Alignment** | Custom Algorithm (`document_reader.py`) | Combines `pdfplumber` tabular grids with `PyMuPDF` narrative streams into unified markdown tables. |

---

### Category B: Natural Language Processing & Schema-Guided Generation

| Algorithm / Technique | Library / Framework | Purpose & Implementation |
| :--- | :--- | :--- |
| **Constrained Grammar Decoding** | `Pydantic v2` + `LangChain` | Constrains LLM sampling to valid JSON conforming to strict Pydantic schemas (`with_structured_output`). |
| **Prompt-Guided Medical NER** | Anthropic Claude 3.5 Sonnet | Identifies clinical entities (dosages, cardiac vessels, valve gradients) using specialized few-shot prompt templates. |
| **Fuzzy String Matching (Levenshtein / Jaro-Winkler)** | Custom Matching Engine (`hospital_detector.py`) | Matches 50+ Indian hospital names (e.g. "Apollo Gleneagles", "Fortis Escorts") from noisy OCR headers. |
| **Temporal Date Normalization** | Custom Parser (`dateutil` + regex) | Standardizes ambiguous Indian date formats (`DD/MM/YYYY`, `DD-Mon-YYYY`, `YYYY-MM-DD`) into ISO-8601 strings. |

---

### Category C: Deterministic Clinical Rule & Expert Systems (0-Token Cost)

| Algorithm / Engine | Module Location | Clinical Logic & Bounds |
| :--- | :--- | :--- |
| **LOINC Biochemical Sanity Bounds Engine** | `backend/app/config/lab_reference.py` | Compares lab test values against biological minimums, maximums, and critical crisis thresholds. |
| **OCR Decimal Shift Repair Heuristic** | `backend/agents/nodes/node_03_5_validate.py` | Detects dropped decimal points (e.g. Serum Creatinine `14 mg/dL` $\to$ repaired to `1.4 mg/dL`). |
| **3-Way Medication Set Difference Reconciliation** | `backend/agents/nodes/node_04_reconcile.py` | Calculates set operations: $\text{PreAdmission} \cap \text{Hospital} \cap \text{Discharge}$ to isolate stopped vs newly prescribed drugs. |
| **Cardiology Clinical Risk Matrix** | `backend/agents/nodes/node_09_quality_check.py` | Evaluates rule trees: If $\text{Stent} == \text{True}$ and $\text{AntiplateletCount} < 2 \implies \text{CRITICAL\_ALERT}$. |
| **Priority Lane Scoring Algorithm** | `backend/agents/nodes/node_09_quality_check.py` | Maps findings to `High Priority` (LVEF $\le 35\%$, AKI), `Medium Priority` (HTN, Dyslipidemia), or `Standard`. |
| **Myers Line-by-Line Visual Diff Algorithm** | `frontend/src/pages/AuditPage.tsx` | Computes shortest edit script between AI draft summary and doctor-approved summary for visual audits. |

---

## 5. Summary Reference Matrix

```
┌──────────────────────────────────────┬────────────────────────────┬─────────────────────────────┬──────────────┬───────────────────────────────┐
│ Layer & Category                     │ Component / Algorithm      │ Purpose                     │ Token Cost   │ Primary Failure Fallback      │
├──────────────────────────────────────┼────────────────────────────┼─────────────────────────────┼──────────────┼───────────────────────────────┤
│ Layer 1: Workflow Orchestration      │ LangGraph StateGraph       │ Deterministic state machine │ 0 Tokens     │ Checkpoint rollback to state  │
│ Layer 2: Fast Classification         │ Gemini 1.5 Flash           │ Document type routing       │ ~300 Tokens  │ Generic fallback extractor    │
│ Layer 2: Clinical Entity Extraction  │ Claude 3.5 Sonnet          │ Structured clinical data    │ ~1.5k Tokens │ Ollama Llama 3 offline mode   │
│ Layer 3: Computer Vision & OCR       │ pdfplumber + Tesseract     │ Table & image extraction    │ 0 Tokens     │ Verification gate failure log │
│ Layer 4: Biochemical Validation      │ LOINC Rule Engine (3.5)    │ Range check & decimal fix   │ 0 Tokens     │ Pass-through with flag        │
│ Layer 4: Hospital Source Detection   │ Regex / Fuzzy Matcher      │ Identifies external clinics │ 0 Tokens     │ Marked as "Unknown Hospital"  │
│ Layer 4: Medication Reconciliation   │ 3-Way Set Difference Engine│ Drug safety & DAPT checks   │ ~2.0k Tokens │ Raw prescription list display │
│ Layer 4: Evidence Grounding          │ Coordinate Span Matcher    │ Page-level citations        │ 0 Tokens     │ Unlinked narrative with alert │
│ Layer 4: Audit Trail & Diffing       │ Myers Diff Engine          │ Immutable audit diffs       │ 0 Tokens     │ Full text revision snapshot   │
└──────────────────────────────────────┴────────────────────────────┴─────────────────────────────┴──────────────┴───────────────────────────────┘
```
