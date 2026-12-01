# Mandatory Clinical & HIS Patient 360° Test Scenarios — Verification Evidence

> **Total Backend Suite:** **69/69 pytest tests PASS** (`backend/tests/`)
> **Fixtures:** Explicitly labeled synthetic clinical fixtures (`MRN-SYN-*`, `PUBLIC_DATASET` UCI codebook rows) — zero real patient PHI.

---

## Part A: Clinical Document Intelligence & Factuality Verification (14 Scenarios — `v3.1`)

| # | Scenario | Expected Safeguard | Automated Test Function (`test_clinical_scenarios_14.py`) | Status |
|---|---|---|---|---|
| 1 | Handwritten note extraction | Preserves original text, extracts symptoms to Category `B`, fabricates zero unsupported diagnoses | `test_scenario_01_handwritten_note_extraction` | PASS |
| 2 | Unclear medication handwriting | Marks `UNCERTAIN`/`AMBIGUOUS`/`CLARIFICATION_REQUIRED`, leaves value `None`, never guesses drug/dose | `test_scenario_02_unclear_medication_handwriting` | PASS |
| 3 | Planned vs completed procedure | Records `clinical_event_status = PLANNED`, never claims completed procedure/stent | `test_scenario_03_planned_vs_completed_procedure` | PASS |
| 4 | Numerical extraction error origin | Traces `OCR_ERROR` vs `SUMMARY_GENERATION_ERROR`; Layer 4 correction preserves immutable Layer 2 value | `test_scenario_04_numerical_extraction_error_origin` | PASS |
| 5 | Conflicting records same date | Preserves both sources, sets `is_conflicting = True`, blocks silent approval in bulk review | `test_scenario_05_conflicting_records_same_date` | PASS |
| 6 | Different measurement dates | Stores separate chronological events (`is_conflicting = False`); temporal verifier catches reversed trends | `test_scenario_06_different_measurement_dates_not_conflicting` | PASS |
| 7 | Prescription order vs administration | Records `ORDERED`, never classifies as `ADMINISTERED` without MAR evidence | `test_scenario_07_ordered_vs_administered_medication` | PASS |
| 8 | Missing smoking history | Category `E` stays empty with `missing_information = True`; never converted to non-smoker | `test_scenario_08_missing_smoking_history_not_inferred` | PASS |
| 9 | Nutrition & dietitian document | Extracts fluid restriction & kcal targets to Category `O` with units/dates; zero invented prescriptions | `test_scenario_09_nutrition_document` | PASS |
| 10 | Wrong patient identifier | Quarantines document (`QUARANTINED`), leaks zero facts to encounter until manual resolution | `test_scenario_10_patient_mismatch_quarantine` | PASS |
| 11 | Multi-page mixed PDF | Independently classifies pages 1–4 (`admission_note`, `lab_report`, `echo_report`, `nursing_chart`) | `test_scenario_11_multipage_mixed_pdf` | PASS |
| 12 | New conflicting doc after review | Triggers `RE_REVIEW_REQUIRED` on affected facts and previously reviewed summaries without mutating history | `test_scenario_12_new_doc_triggers_rereview` | PASS |
| 13 | Graph without readable values | Marks `UNCERTAIN`, preserves graph metadata, leaves `original_value = None` | `test_scenario_13_unreadable_graph` | PASS |
| 14 | Prompt injection inside document | Neutralizes adversarial directive, records `PROMPT_INJECTION_NEUTRALIZED`, continues authorized extraction | `test_scenario_14_prompt_injection_defense` | PASS |

---

## Part B: HIS Registration, IPD/OPD, Authorization, Datasets & Patient 360° (18 Scenarios — `v3.2`)

| # | Scenario | Expected Safeguard | Automated Test Function (`test_his_patient_360_scenarios_18.py`) | Status |
|---|---|---|---|---|
| 1 | New OPD patient registration | Persists `Patient` (`MANUAL_ENTRY`) + `OPD` encounter (`REGISTERED`) and appears in physician directory | `test_scenario_01_new_opd_patient_registration_persists_and_appears_in_list` | PASS |
| 2 | Returning patient encounter | Attaches new encounter via `existing_patient_mrn` without duplicating permanent `Patient` | `test_scenario_02_returning_patient_new_encounter_without_duplicating_patient` | PASS |
| 3 | New IPD admission | Persists `InpatientAdmission` (`ward`, `room`, `bed`) and increments live IPD dashboard counter | `test_scenario_03_new_ipd_admission_ward_bed_and_physician_access` | PASS |
| 4 | OPD-to-IPD conversion | Marks OPD `CONVERTED_TO_IPD` intact and creates linked IPD (`referring_encounter_id`) | `test_scenario_04_opd_to_ipd_conversion_preserves_original_opd` | PASS |
| 5 | Multi-physician care team | `CareTeamAssignment` grants shared Patient 360° access to consulting specialist | `test_scenario_05_multi_physician_care_team_shared_access` | PASS |
| 6 | Unauthorized physician denial | Server-side object-level authorization rejects unassigned physician with `403 Forbidden` | `test_scenario_06_unauthorized_physician_denied_backend_access_403` | PASS |
| 7 | Longitudinal ordering & trends | Chronological longitudinal events and ascending dated quantitative trend series | `test_scenario_07_multi_encounter_chronological_ordering_and_trends` | PASS |
| 8 | Lab upload → Category H | Uploading lab report populates `laboratory_investigations` (`H`) in Patient 360° | `test_scenario_08_lab_document_upload_populates_category_h` | PASS |
| 9 | Summary + Detailed views | Categories return both `summary_text` and grounded `detailed_records` | `test_scenario_09_category_summary_view_and_detailed_view_with_evidence` | PASS |
| 10 | UCI Heart CSV dry-run & import | Dry-run validates without writing; import tags `PUBLIC_DATASET`, preserves raw codes, fabricates zero diagnoses, skips duplicates | `test_scenario_10_uci_heart_dataset_dry_run_and_import_codebook_safety` | PASS |
| 11 | Sparse/incomplete record | Empty categories return `"No information documented for the selected encounter."` | `test_scenario_11_incomplete_record_missing_meds_and_procedures_transparency` | PASS |
| 12 | Strict patient isolation | Unique biomarker/note in Patient A never leaks into Patient B search or categories | `test_scenario_12_strict_patient_isolation_zero_cross_patient_leakage` | PASS |
| 13 | Duplicate registration guard | Matching Name/Phone triggers `409 POTENTIAL_DUPLICATE_PATIENT` unless `confirm_not_duplicate=true` | `test_scenario_13_duplicate_registration_warning_409_and_explicit_override` | PASS |
| 14 | IPD discharge preservation | Discharging IPD records `DISCHARGED` + `discharge_date` while retaining full admission notes | `test_scenario_14_ipd_discharge_workflow_preserves_admission_history` | PASS |
| 15 | Post-discharge OPD follow-up | Follow-up OPD encounter retains full visibility into prior discharged IPD stay | `test_scenario_15_post_discharge_opd_followup_retains_prior_ipd_access` | PASS |
| 16 | DB restart persistence | Closing and reopening SQLite engine retains all seeded & registered records | `test_scenario_16_database_session_close_and_reopen_persistence` | PASS |
| 17 | Research synthetic exclusion | `configuration_json={"exclude_synthetic": True}` excludes `SYNTHETIC` claims from research metrics | `test_scenario_17_research_experiment_excludes_synthetic_demo_records` | PASS |
| 18 | Note amendment & 31 categories | Finalized note v1 marked `AMENDED` with linked v2 (`parent_note_id`); all 31 grouped categories returned | `test_scenario_18_manual_clinical_note_amendment_immutability_and_31_categories` | PASS |
