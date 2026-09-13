# AI Agent Pipeline Specification

> **Status:** FINALIZED — v2.5 (Category Mapping, Hospital Source Detection & Doctor Confirmation Gate)
> **Framework:** LangGraph 0.2+
> **LLMs Supported:** Claude Sonnet (claude-sonnet-4-6) / Google Gemini 1.5 Flash
> **Fallback:** Ollama (llama3.1:8b)

---

## 1. Architecture Principle

> **This is a workflow agent, not an autonomous agent.**
> Every node has deterministic inputs, structured outputs, and strict state assertions.
> **STRICT ZERO-HALLUCINATION ENFORCEMENT:** Prompts mandate extraction and generation *only* from verified input data. If text is missing or unextractable, the pipeline fails safely with explicit diagnostic errors rather than generating imagined clinical narratives.

---

## 2. Inpatient Discharge Workflow Pipeline

```
                    ┌──────────────────┐
                    │   Input: Raw     │
                    │   Document Text  │
                    │   + Patient MRN  │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 1: Safe    │
                    │  PII Stripper    │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 2: Classify│
                    │  Document Type   │
                    └────────┬─────────┘
                             │
       ┌─────────────────────┼─────────────────────┐
       ▼                     ▼                     ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│ lab_report   │      │ other types  │      │ generic      │
│ Prompt       │      │ (9 Prompts)  │      │ fallback     │
└──────┬───────┘      └──────┬───────┘      └──────┬───────┘
       │                     │                     │
┌──────▼───────┐             │                     │
│ Node 3.5:    │             │                     │
│ Deterministic│             │                     │
│ Lab Valid.   │             │                     │
└──────┬───────┘             │                     │
       │                     │                     │
       └─────────────────────┼─────────────────────┘
                             │
               ┌─────────────┴─────────────┐
               │                           │
      ┌────────▼───────┐          ┌────────▼───────┐
      │  Node 4:       │          │  Node 5:       │
      │  Reconcile     │          │  Build         │
      │  Medications   │          │  Timeline      │
      └────────┬───────┘          └────────┬───────┘
               │                           │
               └─────────────┬─────────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 7: Generate│
                    │  Summary         │ (Zero-hallucination prompt)
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 8: Link    │
                    │  Evidence        │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Check & Priority│  [UPDATED in v2.2]
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 10: PII    │
                    │  Re-insert       │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Output:         │
                    │  Summary + Alerts│
                    │  + Priority Cards│
                    └──────────────────┘
```

---

## 3. NEW in v2.1: Outpatient Consultation Summary Workflow

For outpatient encounters (`encounter_type='outpatient_consultation'`), the LangGraph agent executes a specialized **Consultation Workflow**:

```
Input: External Records + Current Exam Form + Chief Complaint
   │
Node 1: PII Scrubbing
   │
Node 2-3: Clinical Entity Extraction (Same nodes as discharge)
   │
Node 4C: Historical Medication Synthesis & Reconciliation
   │
Node 7C: Generate Consultation Summary (10 Structured Outpatient Sections)
   │
Node 8C: Evidence Linker (Grounding claims to external PDFs & physical exam)
   │
Node 9C: Outpatient Cardiology Quality, Alerts & Priority Classification
   │
Node 10C: PII Re-insertion
   │
Output: Consultation Summary + Critical Alerts + Priority Cards
```

### 3.1 Consultation Summary Template (10 Sections)

1. **PATIENT DEMOGRAPHICS & REFERRAL**
   - Patient identity, age, gender, date of consultation.
   - Referring Physician (Dr. Name) and Referring Hospital/Clinic.

2. **PRESENTING COMPLAINT & CHIEF CONCERN**
   - Duration, severity, aggravating/relieving factors of symptoms.

3. **RELEVANT HISTORY (FROM EXTERNAL RECORDS)**
   - Pre-existing cardiovascular disease (CAD, RHD, CHF, AF).
   - Prior interventions (PCI vessels/stents, CABG, Valve replacement with dates and hospitals).
   - Major comorbidities (Diabetes, Hypertension, CKD, Dyslipidemia).

4. **PHYSICAL EXAMINATION FINDINGS**
   - Vitals: Blood Pressure (systolic/diastolic), Heart Rate, SpO2, BMI.
   - Cardiovascular: S1/S2 heart sounds, murmurs, JVP elevation, peripheral edema.
   - Respiratory: Breath sounds, crepitations, wheezing.
   - General: Pallor, cyanosis, clubbing, lymphadenopathy.

5. **DIAGNOSTIC FINDINGS (EXTERNAL & CURRENT)**
   - Prior Echocardiogram (LVEF %, regional wall motion, valve pathology).
   - Coronary Angiogram summary from outside hospital.
   - Recent baseline lab values (Serum Creatinine, Lipid Profile, HbA1c, Troponin).

6. **CLINICAL ASSESSMENT**
   - Synthesized clinical impression and diagnostic conclusion.

7. **MANAGEMENT & INTERVENTIONAL PLAN**
   - Recommended further investigations (e.g., TMT, Dobutamine Stress Echo, CT Coronary Angio).
   - Indication for invasive evaluation or medical optimization.

8. **MEDICATIONS PRESCRIBED / OPTIMIZED**
   - Structured regimen: Drug name, generic composition, dosage, timing (OD/BD), and duration.
   - Clear indication of newly initiated vs continued drugs.

9. **FOLLOW-UP INSTRUCTIONS & RED FLAGS**
   - Specific timeframe for review (e.g., "Review in OPD after 2 weeks with repeat Echo").
   - Warning signs for emergency CCU presentation (chest pain >15 mins, worsening dyspnea, syncope).

10. **REFERRAL BACK / SPECIALIST RECOMMENDATIONS**
    - Formal note and instructions for the referring doctor / local primary care physician.

---

---

## 4. Grounding Rules & Prompt Specifications (NEW in v2.4)

### 4.1 Universal Grounding Rules (Mandatory System Prefix for ALL Prompts)
```
GROUNDING RULES — THESE OVERRIDE EVERYTHING ELSE:
1. You are an EXTRACTION system, not a GENERATION system.
2. You MUST extract information ONLY from the document text provided below.
3. You MUST NOT add, infer, guess, or generate any clinical information that is not explicitly written in the provided text.
4. If a field is not present in the document, set it to null. Do NOT fill it with typical/common values.
5. If the document text is empty, mostly empty, or does not contain medical content, return: {"error": "NO_MEDICAL_CONTENT", "raw_text_preview": "<first 200 chars of input>"} and extract NOTHING.
6. Every extracted value must be traceable to a specific phrase in the input text.
7. Do NOT use your medical knowledge to fill in missing information. Only extract what is written.
```

### 4.2 Dedicated Type-Specific Extractor Prompts
When Node 2 classifies a document, it routes to specialized prompt templates in `/agents/prompts/`:

1. **`extract_lab_report.py`**: Extracts test names, values, units, reference bounds, flags, abnormality direction, and clinical significance. Includes few-shot examples for Thyrocare panels, hospital discharge summaries, and single-panel lipid/CBC profiles.
2. **`extract_echo_report.py`**: Focuses on LVEF %, regional wall motion abnormalities, valve lesions, chamber dimensions, diastolic function, and pericardium.
3. **`extract_cath_report.py`**: Focuses on vessel-by-vessel stenosis (LAD, LCX, RCA, LMCA), interventional details (stent sizes, lesion lengths), access sites, and final TIMI flow.
4. **`extract_discharge_summary.py`**: Handles comprehensive multi-section inpatient records (primary/secondary diagnoses, procedures, hospital course, discharge vitals, follow-up).
5. **`extract_prescription.py`**: Focuses on medication regimens (drug name, dose, frequency, route, duration, special instructions).
6. **`extract_progress_note.py`**: Extracts daily inpatient clinical observations, vitals trajectories, and plan modifications.
7. **`extract_operative_note.py`**: Procedure-specific surgical and interventional details.
8. **`extract_referral.py`**: Referring doctor identity, reason for consultation, and external history.
9. **`extract_imaging.py`**: General non-echo imaging (CT Coronary Angio, Chest X-Ray, Cardiac MRI).
10. **`extract_ecg_text.py`**: Rate, rhythm, axis, PR/QRS/QTc intervals, ST-T segment changes, and diagnostic interpretation.
11. **`extract_clinical.py`**: Generic fallback when classification confidence is $< 0.5$ or document type is unrecognized.

---

## 5. Node 3.5: Deterministic Lab Validation Layer (NEW in v2.3)

Node 3.5 executes deterministically between Node 3 and Node 4:
- **Sanity Limits:** Checks value bounds (e.g. Hemoglobin $2.0 - 25.0\,\text{g/dL}$, WBC $500 - 500{,}000\,\text{cells/µL}$, Platelets $5{,}000 - 2{,}000{,}000$, Creatinine $0.1 - 30.0\,\text{mg/dL}$, Sodium $100 - 180\,\text{mEq/L}$, Potassium $1.0 - 10.0\,\text{mEq/L}$). Values outside sanity ranges are flagged as `POSSIBLE_EXTRACTION_ERROR`.
- **Decimal Sanity Heuristic:** Detects missing OCR decimals (e.g. Hemoglobin $= 132\,\text{g/dL} \rightarrow$ suggest $13.2$).
- **Reference Discrepancy:** Flags conflicts where report text says "Normal" but value is outside reference range, or vice versa.
- **Completeness & Gaps:** Evaluates extracted labs against `CARDIOLOGY_EXPECTED_PANELS` to populate `missing_expected_tests`.

---

## 6. Pipeline State Verification & Hallucination Detection (Node 9)

### 6.1 State Verification Assertions (`verify_pipeline_state`)
Every node validates incoming state before execution:
- Node 2 checks for sanitized text $> 50$ chars.
- Node 3 checks for valid classification and non-empty text.
- Node 7 checks that at least one valid extracted item exists. If empty, raises `PipelineBreakError` and blocks summary generation with clear UI guidance.

### 6.2 Hallucination Detection in Node 9
Node 9 inspects the generated summary:
- Compares claims against extracted data. If diagnoses, procedures, medications, or specific lab values appear in the summary without backing extracted data, tags as `HALLUCINATION`.
- If hallucination count $\ge 2$, summary is rejected and regenerated with strict grounding parameters.

---

## 7. NEW in v2.5 — Category-Grouped Prompt Inputs & Hospital Provenance

### 7.1 Pre-Classification Hospital Detection Step
Prior to document classification (Node 2), the system executes heuristic hospital entity extraction:
- Matches against regex patterns for 50+ major Indian hospital networks (Apollo, Fortis, Max, Manipal, Narayana, SIMS, Medanta, Care, Aster, KIMS, AIIMS, PGI, CMC Vellore, etc.) and Indian cities.
- Detects whether the record is internal (home hospital) or external, storing `source_hospital_name`, `source_hospital_city`, and `hospital_detection_method`.

### 7.2 Doctor Confirmation Permission Gate
Before extracted data is ingested by Node 7 (Summary Generation):
- Extracted items are staged in `acceptance_status="pending"`.
- Doctor reviews and marks items as `"accepted"`, `"modified"`, or `"rejected"` via the Extraction Review interface.
- Summary generation filters and consumes **ONLY** accepted and modified items.

### 7.3 Node 7 Category-Grouped Prompt Assembly
Instead of a flat array of raw data, Node 7 queries `data_category_mapping.py` and organizes data into structured category payloads tagged with hospital source:

```json
{
  "category": "key_imaging",
  "sources": [
    {
      "document": "echo_report_2026.pdf",
      "is_external": false,
      "hospital": "Apollo Hospitals, Chennai",
      "data": {
        "lvef_percent": 40,
        "regional_wall_motion": "Anterior and apical hypokinesia",
        "valves": "Mild MR, No AS"
      }
    },
    {
      "document": "outside_cath_report.pdf",
      "is_external": true,
      "hospital": "SIMS Hospital, Vadapalani",
      "data": {
        "vessels": ["LAD 90% proximal stenosis", "LCX 70% mid stenosis"],
        "intervention": "DES placed to LAD"
      }
    }
  ]
}
```
Each summary section prompt receives solely the category payload relevant to that card, guaranteeing zero cross-contamination and complete hospital provenance.

