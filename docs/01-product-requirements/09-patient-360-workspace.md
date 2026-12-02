# Patient 360° Clinical Workspace

> Source of truth: `PATIENT_360_CATEGORIES` in `backend/app/clinical_workspace/constants.py`.

## 1. Persistent Header
Name, MRN, age/sex, blood group, `data_source` provenance badge, allergies (`Not documented` when absent), encounter switcher, mode/status badge, ward/bed or visit type, attending physician, "Admitted from OPD #id" link, and actions (new encounter, admit to IPD, discharge/complete, add note, upload, care team).

## 2. Behaviour Rules
- Every category has a **Summary View** and **Detailed View**.
- Empty category text is exactly: `No information documented for the selected encounter.`
- Overview measurements are tagged `Current Enc` or `Prior Enc #<id>` with date and unit, so historical values are never shown as current.
- In-patient search is scoped to the single patient; AI summaries are labelled `[AI-GENERATED SUMMARY]`.
- Finalized notes are immutable; amendments create a linked `version + 1` note.

## 3. Groups and 31 Categories (`id`, master code)

| Group | Categories |
|---|---|
| Summary & Identity | 1 Overview (`overview`) · 2 Demographics (`demographics`, A) · 3 Encounter History (`encounter_history`) |
| Presentation & History | 4 Emergency Presentation (`emergency_presentation`, B) · 5 Presenting History (`presenting_history`, C) · 6 Past Medical History (`past_medical_history`, D) · 7 Surgical History (`surgical_history`, D) · 8 Risk Factors (`risk_factors`, E) · 9 Allergies (`allergies`, F) |
| Observations & Labs | 10 Vitals (`vitals`, G) · 11 Laboratory Investigations (`laboratory_investigations`, H) |
| Cardiac & Imaging | 12 ECG (`ecg`, I) · 13 Echocardiography (`echocardiography`, I) · 14 Other Cardiac Investigations (`other_cardiac_investigations`, I) · 15 Radiology (`radiology`, J) |
| Assessment & Therapy | 16 Diagnosis & Assessment (`diagnosis_assessment`, K) · 17 Medications (`medications`, L) · 18 Procedures (`procedures`, M) · 19 Clinical Course & Management (`clinical_course`, R) |
| Multidisciplinary Care | 20 Nursing Assessment (`nursing_assessment`, N) · 21 Nutrition & Dietitian (`nutrition_dietitian`, O) · 22 Specialist Consultations (`specialist_consultations`, P) · 23 Physiotherapy & Rehab (`physiotherapy_rehab`, Q) · 24 Daily Clinical Assessment (`daily_clinical_assessment`, S) |
| Plans & Discharge | 25 Treatment & Advice (`treatment_advice`, U) · 26 Compliance & Adherence (`compliance_adherence`, T) · 27 Discharge & Follow-up (`discharge_followup`, V) |
| Records & Verification | 28 Clinical Documents (`clinical_documents`) · 29 Longitudinal Timeline (`longitudinal_timeline`) · 30 AI Verification (`ai_verification`) · 31 Physician Review (`physician_review`, W) |
