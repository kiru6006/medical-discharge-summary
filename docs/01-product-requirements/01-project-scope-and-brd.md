# Product Scope & Business Requirements Document (BRD)

> **Document ID:** DOC-01-BRD  
> **Status:** FINALIZED — v2.5  
> **Stakeholders:** Chief Medical Officer (CMO), Head of Cardiology, Hospital Operations, Enterprise Architecture

---

## 1. Executive Summary & Clinical Context

In Indian tertiary cardiology centers, discharge summaries and outpatient consultation notes are notoriously time-consuming and prone to human error:
- **Volume & Burnout:** Cardiologists spend **30–45 minutes per patient** manually synthesizing multi-day inpatient stays, lab reports, Echo findings, Angiogram CDs, and handwritten prescriptions.
- **External Record Chaos:** Over **65% of patients** present with disorganized paper reports from previous hospitals (Apollo, Fortis, Max, AIIMS, local diagnostic labs) with inconsistent normal ranges and formatting.
- **Patient Safety Risk:** Manual transcription errors lead to missed critical alerts (e.g. severely depressed LVEF $\le 35\%$, rising Serum Creatinine $> 2.0\text{ mg/dL}$, or missing Dual Antiplatelet Therapy after stent placement).

---

## 2. Business Objectives & Success Metrics

| Business Metric | Baseline (Manual Process) | Target with Cardio Agent | Clinical Impact |
| :--- | :--- | :--- | :--- |
| **Time to Draft Summary** | 35–45 minutes / patient | **< 3 minutes / patient** | 90%+ reduction in documentation time. |
| **Clinical Grounding Accuracy** | Varies (subject to fatigue) | **$\ge 95\%$ benchmark score** | Zero-hallucination guarantee with exact source page citations. |
| **Doctor Review & Sign-Off** | Delayed (often next day) | **Same-day point-of-care** | Expedited patient discharge and pharmacy turnaround. |
| **External Record Indexing** | Mostly unindexed / lost | **100% indexed by hospital source** | Seamless outpatient consultation tracking. |

---

## 3. Product Scope Boundaries

### In Scope (v2.5)
1. **Inpatient Cardiology Discharge Summary Workflow:** Multi-document ingestion, clinical entity extraction, medication reconciliation, timeline synthesis, and export.
2. **Outpatient Consultation Summary Workflow:** Ingestion of external records, current physical examination form, 10-section consultation summary generation.
3. **Doctor Review & Confirmation Gate:** Doctor must review and explicitly accept extracted data before it flows into summary generation.
4. **Data Category Auto-Mapping:** Automatic mapping of extracted entities to designated UI cards (e.g. Echo $\to$ Key Imaging, Blood Tests $\to$ Lab Summary).
5. **Hospital Source Detection:** Automatic identification of 50+ Indian healthcare providers and tagging of external records.
6. **Cardiology Risk Alerts & Priority Cards:** Automatic detection of critical conditions (LVEF $\le 35\%$, AKI, high-risk drug interactions) organized in High/Medium/Standard lanes.

### Out of Scope (Future Roadmap)
- Direct DICOM image pixel rendering (text reports from Echo/Cath are in scope, raw DICOM video streams are out of scope for v2.5).
- Autonomous billing code submission without doctor approval.
- Automatic SMS delivery to patients (exports to PDF/Docx are handled, messaging integrations planned for v3.0).
