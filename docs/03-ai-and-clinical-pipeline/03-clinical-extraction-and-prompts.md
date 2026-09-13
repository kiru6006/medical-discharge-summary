# Clinical Extraction Rules, Prompts & Hospital Source Detection

> **Document ID:** DOC-03-EXT  
> **Status:** FINALIZED — v2.5

---

## 1. Type-Specific Extraction Architecture

The system uses **10 dedicated extraction prompts** matching each specific document type. This eliminates bloated monolithic prompts and ensures maximum extraction precision:

| Document Type | Dedicated Prompt File | Key Entities Extracted |
| :--- | :--- | :--- |
| `lab_report` | `backend/agents/prompts/extract_labs.py` | Test names, values, units, flags, reference ranges. |
| `echo_report` | `backend/agents/prompts/extract_echo.py` | LVEF%, Regional wall motion (RWMA), Valves, PASP. |
| `cath_lab` | `backend/agents/prompts/extract_cath.py` | LMCA, LAD, LCx, RCA lesions, Stent types & sizes, TIMI flow. |
| `ecg_report` | `backend/agents/prompts/extract_ecg.py` | Rhythm, Rate, Axis, PR/QRS/QTc intervals, ST-T changes. |
| `prescription` | `backend/agents/prompts/extract_prescription.py` | Drug name, dosage, frequency, duration, route. |
| `discharge_summary` | `backend/agents/prompts/extract_discharge.py` | Diagnoses, hospital course, interventions, discharge state. |
| `referral_letter` | `backend/agents/prompts/extract_referral.py` | Referring doctor, hospital, reason for transfer, baseline history. |
| `progress_notes` | `backend/agents/prompts/extract_progress.py` | Daily vitals, symptom evolution, clinical adjustments. |
| `op_note` | `backend/agents/prompts/extract_opnote.py` | Surgical procedure, bypass grafts, cross-clamp time, blood loss. |
| `other` | `backend/agents/prompts/extract_generic.py` | Generic structured clinical entity extractor. |

---

## 2. Hospital Source Detection Engine

The Hospital Source Detector (`backend/app/services/hospital_detector.py`) operates as a **0-token deterministic matcher** detecting 50+ major Indian healthcare providers from document headers and text metadata:

```python
# Hospital Registry Examples
HOSPITAL_PATTERNS = {
    "Apollo Hospitals": [r"apollo\s+(hospital|health|speciality)", r"indraprastha\s+apollo"],
    "Fortis Healthcare": [r"fortis\s+(hospital|healthcare|escorts)", r"escorts\s+heart"],
    "Max Super Speciality Hospital": [r"max\s+super\s+speciality", r"max\s+healthcare"],
    "AIIMS": [r"all\s+india\s+institute\s+of\s+medical\s+sciences", r"aiims\s+(new\s+delhi|rishikesh)"],
    "Narayana Health": [r"narayana\s+(health|hrudayalaya|institute)", r"narayana\s+superspeciality"],
    "Medanta - The Medicity": [r"medanta", r"the\s+medicity"],
    "Manipal Hospitals": [r"manipal\s+(hospital|health)"],
    "Ruby Hall Clinic": [r"ruby\s+hall\s+clinic"],
    "Care Hospitals": [r"care\s+hospital"],
    "Asian Heart Institute": [r"asian\s+heart\s+institute"],
    # + 40 additional regional hospitals & labs
}
```

If the detected hospital differs from the system configured home hospital, the document is tagged with `is_external = True` and displayed with external badges in the UI.
