# Clinical & HIS Test Scenarios — Verification Evidence

> **Suite:** 74/74 pytest tests PASS (`backend/tests/`). All fixtures are synthetic or public-dataset rows; no real PHI.

## Part A — Clinical Document Intelligence & Factuality (14 scenarios)
File: `backend/tests/test_clinical_scenarios_14.py`

| # | Scenario | Safeguard | Test | Status |
|---|---|---|---|---|
| 1 | Handwritten note extraction | Original text preserved; no invented diagnosis | `test_scenario_01_handwritten_note_extraction` | PASS |
| 2 | Unclear medication handwriting | Marked uncertain; value left `None` | `test_scenario_02_unclear_medication_handwriting` | PASS |
| 3 | Planned vs completed procedure | `PLANNED` never reported as done | `test_scenario_03_planned_vs_completed_procedure` | PASS |
| 4 | Numerical error origin | `OCR_ERROR` vs summary error traced; original immutable | `test_scenario_04_numerical_extraction_error_origin` | PASS |
| 5 | Conflicting records, same date | Both kept; blocked from bulk approval | `test_scenario_05_conflicting_records_same_date` | PASS |
| 6 | Different measurement dates | Separate events, not conflicting | `test_scenario_06_different_measurement_dates_not_conflicting` | PASS |
| 7 | Order vs administration | `ORDERED` never becomes `ADMINISTERED` | `test_scenario_07_ordered_vs_administered_medication` | PASS |
| 8 | Missing smoking history | Not inferred as non-smoker | `test_scenario_08_missing_smoking_history_not_inferred` | PASS |
| 9 | Nutrition document | Targets extracted to category O | `test_scenario_09_nutrition_document` | PASS |
| 10 | Wrong patient identifier | Document quarantined | `test_scenario_10_patient_mismatch_quarantine` | PASS |
| 11 | Multi-page mixed PDF | Pages classified independently | `test_scenario_11_multipage_mixed_pdf` | PASS |
| 12 | New conflicting doc after review | `RE_REVIEW_REQUIRED` triggered | `test_scenario_12_new_doc_triggers_rereview` | PASS |
| 13 | Unreadable graph | Marked uncertain, no guessed values | `test_scenario_13_unreadable_graph` | PASS |
| 14 | Prompt injection in document | Directive neutralized | `test_scenario_14_prompt_injection_defense` | PASS |

## Part B — HIS, IPD/OPD, Authorization, Datasets, Patient 360° (18 scenarios)
File: `backend/tests/test_his_patient_360_scenarios_18.py`

| # | Scenario | Test | Status |
|---|---|---|---|
| 1 | New OPD registration persists and lists | `test_scenario_01_new_opd_patient_registration_persists_and_appears_in_list` | PASS |
| 2 | Returning patient, no duplicate `Patient` | `test_scenario_02_returning_patient_new_encounter_without_duplicating_patient` | PASS |
| 3 | IPD admission with ward/bed | `test_scenario_03_new_ipd_admission_ward_bed_and_physician_access` | PASS |
| 4 | OPD→IPD keeps OPD, links IPD | `test_scenario_04_opd_to_ipd_conversion_preserves_original_opd` | PASS |
| 5 | Shared care team access | `test_scenario_05_multi_physician_care_team_shared_access` | PASS |
| 6 | Unauthorized physician gets `403` | `test_scenario_06_unauthorized_physician_denied_backend_access_403` | PASS |
| 7 | Chronological longitudinal order | `test_scenario_07_multi_encounter_chronological_ordering_and_trends` | PASS |
| 8 | Lab upload fills category H | `test_scenario_08_lab_document_upload_populates_category_h` | PASS |
| 9 | Summary and detailed views | `test_scenario_09_category_summary_view_and_detailed_view_with_evidence` | PASS |
| 10 | UCI dry-run/import, no fabricated diagnosis | `test_scenario_10_uci_heart_dataset_dry_run_and_import_codebook_safety` | PASS |
| 11 | Sparse record shows "No information documented…" | `test_scenario_11_incomplete_record_missing_meds_and_procedures_transparency` | PASS |
| 12 | No cross-patient leakage | `test_scenario_12_strict_patient_isolation_zero_cross_patient_leakage` | PASS |
| 13 | Duplicate registration `409` + override | `test_scenario_13_duplicate_registration_warning_409_and_explicit_override` | PASS |
| 14 | IPD discharge keeps history | `test_scenario_14_ipd_discharge_workflow_preserves_admission_history` | PASS |
| 15 | Post-discharge OPD sees prior IPD | `test_scenario_15_post_discharge_opd_followup_retains_prior_ipd_access` | PASS |
| 16 | Persistence across DB reopen | `test_scenario_16_database_session_close_and_reopen_persistence` | PASS |
| 17 | Research run excludes synthetic | `test_scenario_17_research_experiment_excludes_synthetic_demo_records` | PASS |
| 18 | Note amendment + 31 categories | `test_scenario_18_manual_clinical_note_amendment_immutability_and_31_categories` | PASS |

## Part C — State-Machine & Atomicity Regressions (5 tests)
File: `backend/tests/test_his_state_machine_regressions.py`

| Test | Guards against |
|---|---|
| `test_double_discharge_rejected` | Repeat discharge overwriting data (`409`) |
| `test_double_opd_conversion_rejected` | One OPD spawning several IPDs (`409`) |
| `test_converted_opd_is_read_only` | Completing a converted OPD (`409`) |
| `test_pending_review_scope_filters_directory` | Silent no-op `pending_review` filter |
| `test_registration_is_atomic_on_failure` | Patient left without encounter after a failure |
