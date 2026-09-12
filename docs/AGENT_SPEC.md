# AI Agent Pipeline Specification

> **Status:** FINALIZED — v2.2 (Priority-Based Summary Cards & Inline Edit Mode)
> **Framework:** LangGraph 0.2+
> **LLMs Supported:** Claude Sonnet (claude-sonnet-4-6) / Google Gemini 1.5 Flash
> **Fallback:** Ollama (llama3.1:8b)

---

## 1. Architecture Principle

> **This is a workflow agent, not an autonomous agent.**
> Every node has deterministic inputs, structured outputs, and no tool-use loops.
> The LLM is called with explicit JSON schemas — it extracts and generates, never decides.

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
                    │  Node 1: PII     │
                    │  Strip           │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 2: Classify│
                    │  Document Type   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 3: Extract │
                    │  Clinical Data   │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
     ┌────────▼───────┐ ┌───▼──────┐ ┌────▼────────┐
     │  Node 4:       │ │ Node 5:  │ │ Node 6:     │
     │  Reconcile     │ │ Build    │ │ Score       │
     │  Medications   │ │ Timeline │ │ Risk        │
     └────────┬───────┘ └───┬──────┘ └────┬────────┘
              │              │              │
              └──────────────┼──────────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 7: Generate│
                    │  Summary         │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 8: Link    │
                    │  Evidence        │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Node 9: Quality │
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

## 4. Prompt Specifications

### 4.1 Inpatient Summary Generator (`/agents/prompts/generate_summary.py`)
Generates 11 hospitalization discharge sections.

### 4.2 Outpatient Consultation Generator (`/agents/prompts/generate_consultation.py`)

```python
"""
System Prompt for Outpatient Consultation Summary Generation:
You are an expert cardiologist writing an Outpatient Consultation Summary.
Synthesize the patient's external medical records and current physical examination findings into a professional, structured consultation report.

RULES:
- Ground every historical finding in the provided external records.
- Incorporate all vitals and examination findings from the physical exam form.
- For missing critical data, tag with [VERIFY: <reason>].
- Return JSON matching the 10 consultation sections.
"""
```

---

## 5. NEW in v2.2 — Quality Check & Priority Classification Engine (Node 9)

In v2.2, **Node 9** evaluates clinical quality, checks post-ACS guidelines, derives critical alert pills, and assigns card priority and edit mode formats:

### 5.1 Card Priority Assignment Rules

After generating sections, Node 9 assigns each card to one of 4 priority lanes:

| Priority Lane | Color & Border | Default Sections Assigned |
|---|---|---|
| 🔴 **CRITICAL** | Red-600 (4px left border) | • `primary_diagnosis`<br>• `medications_at_discharge` / `medications_prescribed`<br>• `critical_lab_values` (any lab > 2x URL or dangerously trending)<br>• **Any card with unresolved `[VERIFY]` flags** (auto-promoted, `auto_promoted=true`) |
| 🟠 **HIGH** | Amber-600 (4px left border) | • `procedures`<br>• `key_imaging` (Echo + Cath combined)<br>• `comorbidities`<br>• `risk_scores` (CHA2DS2-VASc, GRACE, TIMI — if calculated) |
| 🟡 **MEDIUM** | Yellow-500 (4px left border) | • `hospital_course` (narrative)<br>• `lab_summary` (admit vs discharge comparison table)<br>• `secondary_diagnoses` |
| 🟢 **STANDARD** | Green-600 (4px left border) | • `follow_up_plan` / `follow_up_advice`<br>• `condition_at_discharge`<br>• `warning_signs`<br>• `patient_education`<br>• `referral_back` |

### 5.2 Section Format UI Mapping

Node 9 assigns `section_format` to designate the specialized editor UI when a doctor clicks a card:

- **`text`**: `primary_diagnosis`, `hospital_course`, `condition_at_discharge`, `follow_up_plan`, `warning_signs`, `patient_education`, `comorbidities`, `secondary_diagnoses`, `referral_back`. *(Uses auto-expanding `TextEditor`)*
- **`table`**: `medications_at_discharge`, `medications_prescribed`, `lab_summary`, `critical_lab_values`. *(Uses `MedTableEditor` or `LabTableEditor` with dropdowns and add row)*
- **`structured_form`**: `procedures`, `key_imaging`, `risk_scores`. *(Uses labeled `ImagingFormEditor` or `ProcedureFormEditor`)*

### 5.3 Critical Alerts Extraction

Node 9 computes a list of `CriticalAlert` objects for the sticky Critical Alerts Bar:
1. **Lab Value Outliers**: Any lab value > 2x upper reference limit (e.g. Troponin I Peak: 3.4 ng/mL).
2. **Lab Deltas**: Significant clinical change from baseline (e.g. Serum Creatinine rise > 0.3 mg/dL).
3. **Unresolved `[VERIFY]` Flags**: Total count + brief description of items flagged for doctor review.
4. **Guideline Gaps**: Checks for the 4-Pillar post-ACS regimen (DAPT, High-Intensity Statin, Beta-blocker, ACEi/ARB).

