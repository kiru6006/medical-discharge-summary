# Physician Dashboard & Authorized Patient Directory

## 1. Real-Time Operational Counters (`GET /api/v1/physicians/me/dashboard`)
Every counter is computed dynamically from SQLAlchemy queries scoped to the authenticated `HealthcareProfessional`:
1. **My Assigned Patients:** Distinct patients where the clinician holds an active `CareTeamAssignment` (or organization-wide scope for `access_all_org_patients` roles).
2. **Active IPD Admissions:** Authorized encounters with `encounter_mode == "IPD"` and `clinical_status_code != "DISCHARGED"`.
3. **Today's OPD Consultations:** Authorized `OPD` encounters scheduled/admitted today.
4. **Scheduled Follow-Ups:** Encounters with upcoming `follow_up_date` in `OutpatientConsultation` or `InpatientAdmission`.
5. **Pending Physician Reviews:** Extracted `ClinicalFact` rows with `human_review_status == "PENDING_REVIEW"` across authorized encounters.
6. **Unresolved Discrepancies:** Extracted `ClinicalFact` rows flagged `is_conflicting == True` awaiting clinical resolution.

## 2. Authorized Patient Directory (`GET /api/v1/physicians/me/patients`)
- **View Modes:** Responsive **Table View** and **Compact Card/List View**.
- **Filters:** Scope (`all`, `ACTIVE_IPD`, `TODAYS_OPD`, `FOLLOW_UPS`, `PENDING_REVIEWS`), Department, Data Provenance (`MANUAL_ENTRY`, `PUBLIC_DATASET`, `SYNTHETIC`), Document Presence, and text search (`MRN`, `Name`, `Phone`, `Clinical Reason`).
- **Quick Actions:** Register OPD Patient, Direct IPD Admission, Pending Reviews Hub, and Dataset Dry-Run / Provenance Import Drawer.
