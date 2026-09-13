# Patient Timeline, Medication Reconciliation & Change Detection

> **Document ID:** DOC-03-TIM  
> **Status:** FINALIZED — v2.5

---

## 1. Clinical Timeline Synthesis (Node 5)

The Timeline Builder extracts date-stamped events across all uploaded records and constructs an interactive chronological progression of the patient's stay:

```
[Admission Date] ──► [Lab Deterioration] ──► [Echo & Angiogram] ──► [PCI / Stent] ──► [Post-op Recovery] ──► [Discharge]
```

### Timeline Event Schema:
- `event_date`: Extracted ISO-8601 date.
- `event_title`: Short descriptor (e.g. "Primary Angioplasty to LAD").
- `event_category`: `admission`, `diagnostic`, `procedure`, `medication_change`, `complication`, `discharge`.
- `description`: Clinically relevant details.
- `source_document_id`: Clickable reference to original document.

---

## 2. Medication Reconciliation & Change Detection (Node 4)

Medication errors at discharge represent one of the leading causes of 30-day cardiology readmissions. Node 4 executes a 3-way reconciliation:

```
┌───────────────────────────┐      ┌───────────────────────────┐      ┌───────────────────────────┐
│   Pre-Admission Drugs     │  vs  │     In-Hospital Drugs     │  vs  │   Discharge Prescription  │
└─────────────┬─────────────┘      └─────────────┬─────────────┘      └─────────────┬─────────────┘
              │                                  │                                  │
              └──────────────────────────────────┼──────────────────────────────────┘
                                                 │
                                     ┌───────────▼───────────┐
                                     │ Reconciliation Engine │
                                     └───────────┬───────────┘
                                                 │
                     ┌───────────────────────────┼───────────────────────────┐
                     ▼                           ▼                           ▼
            [CONTINUED DRUGS]          [DISCONTINUED DRUGS]          [NEWLY STARTED DRUGS]
            (e.g. Aspirin 75mg)        (e.g. Metformin paused)       (e.g. Ticagrelor 90mg BD)
```

### Cardiology Safety Checks:
- **Dual Antiplatelet Therapy (DAPT):** If a stent is placed, flags if Aspirin + P2Y12 inhibitor (Clopidogrel / Ticagrelor / Prasugrel) is missing.
- **Beta-Blocker & ACEi/ARNI:** Checks for GDMT titration in patients with reduced EF.
- **Statin Intensity:** Checks for High-Intensity Statin (Atorvastatin 40/80mg or Rosuvastatin 20/40mg) in post-ACS patients.
