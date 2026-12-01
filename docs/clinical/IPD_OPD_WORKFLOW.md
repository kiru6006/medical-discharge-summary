# Inpatient (IPD) & Outpatient (OPD) Clinical Workflow Architecture

## 1. Separation of Permanent Patient Identity & Encounters
- **`Patient` (Permanent Entity):** Stores lifelong hospital MRN, demographics, contact/emergency details, blood group, known allergies, and provenance (`MANUAL_ENTRY`, `PUBLIC_DATASET`, `SYNTHETIC`). Never duplicated on returning visits.
- **`Encounter` (Clinical Episode):** Represents a distinct `OPD` consultation or `IPD` admission linked via `patient_id`.

## 2. Outpatient (OPD) Lifecycle
- **Sub-record:** `OutpatientConsultation` (`consultation_uid`, `visit_type`, `referral_source`, `visit_status`, `follow_up_date`).
- **Controlled Status Transitions:**
  - `REGISTERED` → `IN_PROGRESS` → `COMPLETED`
  - `REGISTERED` / `IN_PROGRESS` → `CONVERTED_TO_IPD`
  - `REGISTERED` → `CANCELLED`
- **Visit Types:** `First Consultation`, `Follow-up`, `Post-Discharge Follow-up`, `Emergency OPD`, `Referral Consultation`.

## 3. Inpatient (IPD) Lifecycle
- **Sub-record:** `InpatientAdmission` (`admission_uid`, `admission_type`, `ward`, `room`, `bed`, `admission_status`, `discharge_condition`, `discharge_advice`, `follow_up_date`).
- **Controlled Status Transitions:**
  - `ADMITTED` → `IN_PROGRESS` → `READY_FOR_DISCHARGE` → `DISCHARGED`
- **Discharge Safety:** Finalizing discharge records `discharge_date` and `discharge_condition` while preserving all admission notes, daily progress assessments, laboratory extractions, and audit history.

## 4. OPD-to-IPD Escalation (`POST /api/v1/encounters/{id}/admit`)
1. Validates caller authorization on the source OPD encounter.
2. Marks source OPD encounter `clinical_status_code = "CONVERTED_TO_IPD"` without deleting or mutating OPD notes or extracted facts.
3. Creates a new `IPD` `Encounter` + `InpatientAdmission` with `referring_encounter_id = opd_encounter.id`.
4. Copies active `CareTeamAssignment` records so treating clinicians retain seamless continuity into the inpatient stay.
