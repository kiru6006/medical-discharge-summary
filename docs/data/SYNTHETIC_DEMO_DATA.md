# Synthetic Demo Data Architecture (`app/clinical_workspace/demo_seed.py`)

## 1. Deterministic, Idempotent Seeding
- Executed automatically in non-production environments (`ensure_his_demo_seed(db)`).
- Creates:
  - **1 Organization:** `ORG-APOLLO-DEMO` (`Apollo Heart & Vascular Institute (Synthetic Demo)`)
  - **6 Clinical Departments:** Cardiology, Internal Medicine, Emergency Medicine, Cardiac ICU / CCU, Radiology, Clinical Nutrition
  - **7 Demo Clinician Accounts:** `dr.sharma`, `dr.menon`, `dr.verma`, `rn.priya`, `dt.ananya`, `res.kiran`, `admin.his`
  - **30 Synthetic Patients (`MRN-SYN-3001` .. `MRN-SYN-3030`)** spanning 10 cardiology clinical scenarios (Chest pain evaluation, CAD, HTN follow-up, Heart failure, Arrhythmia, Post-PCI, Post-CABG, Dyslipidemia, Diabetes cardiac review, CKD consult, plus intentional sparse/incomplete subject `MRN-SYN-3030`).
  - **72 Encounters:** Active IPD admissions, Today's OPD visits, Discharged IPD episodes, Scheduled Follow-ups, Shared CareTeam assignments, Pending Review items, and Conflicting LVEF / Medication test cases.

## 2. Explicit Synthetic Watermarking
- Every seeded patient and encounter carries `data_source = "SYNTHETIC"`.
- Every seeded synthetic clinical document embeds the header:
  `"SYNTHETIC CLINICAL DOCUMENT — NOT A REAL PATIENT RECORD."`
- Static GitHub Pages fallback (`frontend/src/services/staticDemoAdapter.ts`) mirrors this synthetic cohort in browser `localStorage` and displays a persistent amber banner (`SYNTHETIC STATIC DEMO MODE`).
