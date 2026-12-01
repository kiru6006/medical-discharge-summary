# Data Provenance & Research Separation Policy

## 1. Five Mandatory Provenance Classes (`DataSourceProvenance`)
1. `SYNTHETIC` — Deterministically generated demo records (`MRN-SYN-*`) or Synthea synthetic cohorts.
2. `PUBLIC_DATASET` — Publicly licensed research datasets imported via validated adapters (e.g., UCI Heart Disease CC BY 4.0).
3. `RESTRICTED_RESEARCH_DATASET` — Credentialed clinical corpora under DUA (e.g., MIMIC-IV; never committed to source control).
4. `AUTHORIZED_CLINICAL_RECORD` — Hospital EHR / HL7 / FHIR records ingested in authorized clinical deployments.
5. `MANUAL_ENTRY` — Direct clinician registration, consultation/admission intake, and authored clinical notes.

## 2. End-to-End Provenance Visibility & Isolation
- Displayed as a color-coded badge on **Physician Directory rows**, **Patient Registration**, and **Patient 360° Persistent Header**.
- Filterable in `GET /api/v1/physicians/me/patients?data_source=...`.
- **Research Benchmark Integrity:** `POST /api/v1/experiments` supports `configuration_json: {"exclude_synthetic": true}` (verified in Scenario 17) so `SYNTHETIC` demo records never contaminate clinical factuality or hallucination detection metrics.
