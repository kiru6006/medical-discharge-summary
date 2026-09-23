# 📸 Cardiology Summary Agent — Visual Use Case Walkthrough

This document showcases the user interfaces and clinical workflows of the **Cardiology Discharge & Consultation Summary AI Agent**, organized by clinical use case.

---

## 📑 Use Case Index

| Use Case ID | Title | Primary Capability | Screenshot |
|---|---|---|---|
| **UC-00** | [Clinical Dashboard & Roster](#uc-00-clinical-dashboard--inpatient-roster) | Patient triage, encounter metrics, draft tracking | [`uc00_cardiology_dashboard.png`](screenshots/uc00_cardiology_dashboard.png) |
| **UC-01 / UC-14** | [Multi-Document Upload & Dual OCR](#uc-01--uc-14-multi-document-upload--dual-ocr-parser) | PDF/Image intake, layout OCR, extraction health | [`uc01_document_upload_ocr.png`](screenshots/uc01_document_upload_ocr.png) |
| **UC-02** | [11-Section AI Discharge Summary](#uc-02-structured-11-section-discharge-summary) | 4-lane priority cards, critical alerts bar | [`uc02_ai_discharge_summary.png`](screenshots/uc02_ai_discharge_summary.png) |
| **UC-03** | [Longitudinal Clinical Timeline](#uc-03-longitudinal-clinical-timeline) | Chronological milestones & severity tagging | [`uc03_clinical_timeline.png`](screenshots/uc03_clinical_timeline.png) |
| **UC-04** | [Cross-Hospitalization Comparison](#uc-04-cross-hospitalization-comparison--echo-ef-trends) | Longitudinal multi-visit comparison & med diffs | [`uc04_longitudinal_visit_compare.png`](screenshots/uc04_longitudinal_visit_compare.png) |
| **UC-06** | [Medication Reconciliation & GDMT](#uc-06-medication-reconciliation--4-pillar-gdmt-checks) | 4-Pillar post-ACS check, Indian generics | [`uc06_medication_reconciliation.png`](screenshots/uc06_medication_reconciliation.png) |
| **UC-07** | [Evidence Grounding & Citations](#uc-07-evidence-grounding--sentence-citations) | `E1` sentence-level grounding, confidence | [`uc07_evidence_citations.png`](screenshots/uc07_evidence_citations.png) |
| **UC-08 / UC-15** | [Doctor Review & Card Editing](#uc-08--uc-15-doctor-review-inline-editing--approval-gate) | Inline editing (`⌘S`), [VERIFY] tag resolution | [`uc08_doctor_approval_gate.png`](screenshots/uc08_doctor_approval_gate.png) |
| **UC-09** | [Immutable Clinical Audit Trail](#uc-09-immutable-clinical-audit-trail) | HIPAA/DPDP compliance log & actor diffs | [`uc09_clinical_audit_trail.png`](screenshots/uc09_clinical_audit_trail.png) |
| **UC-10** | [First-Time Walk-In Registration](#uc-10-first-time-walk-in-patient-registration) | Demographics, referring hospital, insurance | [`uc10_patient_registration.png`](screenshots/uc10_patient_registration.png) |
| **UC-11** | [External Records Intake & Provenance](#uc-11-external-records-intake--hospital-provenance) | Outside hospital tags (Apollo, Quest, Manipal) | [`uc11_external_hospital_intake.png`](screenshots/uc11_external_hospital_intake.png) |
| **UC-12** | [Bedside Physical Examination](#uc-12-bedside-physical-examination--cvs-assessment) | Vitals, BMI, S1/S2 heart sounds, JVP, edema | [`uc12_outpatient_physical_exam.png`](screenshots/uc12_outpatient_physical_exam.png) |
| **UC-13** | [Cardiology Lab Panel & Biomarkers](#uc-13-quantitative-cardiac-biomarkers--lab-panel) | Troponin-I, NT-proBNP, abnormal flags | [`uc13_cardiology_lab_panel.png`](screenshots/uc13_cardiology_lab_panel.png) |

---

## UC-00: Clinical Dashboard & Inpatient Roster

The central operational dashboard provides interventional cardiologists and care teams with immediate oversight of admitted inpatients, outpatient consultations, draft AI summaries awaiting review, and finalized discharge summaries.

![Cardiology Clinical Dashboard](screenshots/uc00_cardiology_dashboard.png)

- **KPI Metric Banners:** Real-time counters for active inpatients, pending drafts, and approved summaries.
- **Unified Patient Search:** Multi-attribute search across MRN, patient name, contact phone, and insurance ID.
- **Direct Navigation:** Jump to walk-in registration, dossier review, or system audit trail.

---

## UC-01 & UC-14: Multi-Document Upload & Dual OCR Parser

Clinicians can upload multi-source clinical documents (cath lab angiography discs, 2D echo reports, admission case sheets, biochemistry panels). The dual OCR extraction engine runs PyMuPDF direct extraction with automatic fallback to layout-aware table parsers and OCR.

![Document Upload and Dual OCR](screenshots/uc01_document_upload_ocr.png)

- **Multi-File Drag & Drop:** Upload multiple PDFs or images simultaneously up to 25MB each.
- **External Hospital Badging:** Automatic provenance tagging (`Apollo Hospitals - External`, `Quest Central Diagnostics`).
- **Extraction Health & Diagnostics:** Status indicators displaying OCR confidence percentage and extracted character counts.

---

## UC-02: Structured 11-Section Discharge Summary

Generates a fully grounded, 11-section cardiology discharge summary in under 4 seconds using local hybrid LLM inference. Summary sections are classified into intuitive clinical priority lanes.

![Structured 11-Section Discharge Summary](screenshots/uc02_ai_discharge_summary.png)

- **Sticky Critical Alerts Bar:** Highlights life-critical findings (peak Troponin-I, severe LV dysfunction, GDMT guideline gaps, active `[VERIFY]` tags).
- **Category Auto-Mapping:** Card-by-card completeness tracking indicating mapped, partial, and unmapped cardiology data points.
- **4-Lane Priority Grid:**
  - 🔴 **Critical:** Primary Diagnosis, Discharge Medications, Critical Labs, Flagged Sections.
  - 🟠 **High:** Interventional Procedures (CABG, PCI), Echo & Cath Findings, Comorbidities.
  - 🟡 **Medium:** Hospital Course, Biochemistry Profiles, Secondary Diagnoses.
  - 🟢 **Standard:** Condition at Discharge, Follow-up Instructions, Warning Signs.

---

## UC-03: Longitudinal Clinical Timeline

Provides a chronological visualization of the patient's entire hospitalization milestone course — from emergency department triage to surgical revascularization, post-op telemetry, and discharge stabilization.

![Longitudinal Clinical Timeline](screenshots/uc03_clinical_timeline.png)

- **Milestone Grouping:** Filter by Procedures, Diagnostics, Medication Titrations, and Clinical Progress.
- **Severity-Coded Badges:** Immediate visual distinction for Critical, Warning, and Informational events.

---

## UC-04: Cross-Hospitalization Comparison & Echo EF Trends

Enables cardiologists to compare consecutive admissions side-by-side to track disease progression, ejection fraction trends, and medication reconciliation diffs over time.

![Longitudinal Visit Comparison](screenshots/uc04_longitudinal_visit_compare.png)

- **Side-by-Side Encounter Headers:** Compares admission dates, attending cardiologists, and primary diagnoses.
- **Medication Diff Classification:** Visualizes newly added, dose-modified, and discontinued drugs between visits.

---

## UC-06: Medication Reconciliation & 4-Pillar GDMT Checks

Performs automated medication reconciliation comparing pre-admission regimens against discharge orders, with built-in validation against ACC/AHA 4-Pillar post-ACS guideline-directed medical therapy.

![Medication Reconciliation and GDMT](screenshots/uc06_medication_reconciliation.png)

- **4-Pillars Compliance Check:** DAPT protocol (Aspirin + Ticagrelor/Clopidogrel), High-Intensity Statin (Atorvastatin 80mg), Beta-Blocker (Metoprolol), and ACEi/ARB/ARNI.
- **Indian Generic Formula Mapping:** Clear mapping of Indian brand names (e.g. *Ecosprin*, *Atorva*, *Brilinta*, *Cardace*) to standard generic entities.
- **Status Change Indications:** Explicit documentation for dose escalations, newly started drugs, and continuation rationale.

---

## UC-07: Evidence Grounding & Sentence Citations

Every sentence and structured datum generated by the AI agent is anchored to exact source documents with interactive citation badges (`E1`, `E2`).

![Evidence Grounding and Citations](screenshots/uc07_evidence_citations.png)

- **Sentence-Level Grounding:** Interactive tags linking synthesized statements back to source lab or imaging reports.
- **Confidence Scoring:** Displays extraction confidence metrics and original source text snippets.

---

## UC-08 & UC-15: Doctor Review, Inline Editing & Approval Gate

Clinicians retain complete editorial authority with focused in-place markdown editors, keyboard shortcuts (`⌘S` / `Ctrl+S`), and a mandatory approval gate preventing summary finalization if unresolved `[VERIFY]` flags exist.

![Doctor Review and Inline Editing](screenshots/uc08_doctor_approval_gate.png)

- **Inline Text & Table Editors:** Direct editing of narrative and tabular cards with ambient sibling card dimming.
- **Physician Attestation:** Doctor signature input with one-click approval and instant formatted PDF export.

---

## UC-09: Immutable Clinical Audit Trail

A tamper-evident, append-only clinical audit log records every action taken across the platform to ensure full HIPAA, DPDP (India), and NABH regulatory compliance.

![Clinical Audit Trail](screenshots/uc09_clinical_audit_trail.png)

- **Granular Event Capture:** Logs document uploads, OCR extractions, summary generation, doctor edits, flag resolutions, and sign-offs.
- **Actor & Timestamp Provenance:** Detailed recording of physician identity, action type, entity ID, and change descriptions.

---

## UC-10: First-Time Walk-In Patient Registration

Front-desk and cardiology clinic staff can register new walk-in patients with automatic Medical Record Number (`MRN`) generation and referral tracking.

![Patient Registration Portal](screenshots/uc10_patient_registration.png)

- **Demographics & Emergency Contact:** Comprehensive intake for patient age, blood group, phone, and next-of-kin details.
- **Referring Doctor & Hospital:** Captures outside physician referrals and insurance policy information.

---

## UC-11: External Records Intake & Hospital Provenance

Aggregates historical documentation and prior hospital discharge summaries from external institutions into a unified longitudinal record.

![External Records Intake](screenshots/uc11_external_hospital_intake.png)

- **Source Hospital Tagging:** Distinguishes external hospital records (e.g. Apollo Hospitals, Quest Central Diagnostics, Manipal Hospital).
- **Longitudinal Risk Profiles:** Auto-populates comorbidity history and baseline medication profiles.

---

## UC-12: Bedside Physical Examination & CVS Assessment

Structured physical examination intake module capturing comprehensive cardiovascular and systemic findings.

![Physical Examination](screenshots/uc12_outpatient_physical_exam.png)

- **Vitals & Anthropometry:** Heart rate, systolic/diastolic BP, SpO2, respiratory rate, temperature, weight, height, and automated BMI calculation.
- **Cardiovascular System (CVS):** Heart sounds (S1, S2, S3/S4 gallop), murmurs/rubs, Jugular Venous Pressure (JVP), and peripheral pedal edema grading.

---

## UC-13: Quantitative Cardiac Biomarkers & Lab Panel

Structured laboratory investigation panel providing grouped cardiac biomarkers, renal function tests, electrolytes, and lipid profiles with abnormal range highlighting.

![Cardiology Lab Panel](screenshots/uc13_cardiology_lab_panel.png)

- **Abnormality Tagging:** Immediate color-coded flags for elevated Troponin-I, CK-MB, and Serum Creatinine.
- **Missing Investigation Alerts:** Proactively alerts clinicians when expected baseline cardiac tests are missing from the record.

---
