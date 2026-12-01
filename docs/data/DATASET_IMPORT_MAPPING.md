# Dataset Import Field Mapping & Codebook Safety

## 1. UCI Heart Disease CSV Adapter (`app/imports/uci_heart_adapter.py`)
Supports both explicit 15-column headers (`patient_id`, `age`, `sex`, `chest_pain_type`, `resting_bp_mmhg`, `cholesterol_mg_dl`, `fasting_blood_sugar_gt_120`, `resting_ecg`, `max_heart_rate`, `exercise_angina`, `st_depression`, `st_slope`, `major_vessels`, `thalassemia`, `heart_disease_target`) and standard Cleveland short headers (`cp`, `trestbps`, `chol`, `fbs`, `restecg`, `thalach`, `exang`, `oldpeak`, `slope`, `ca`, `thal`, `num`).

### Mandatory Anti-Fabrication & Codebook Rules
- **`thalassemia` / `thal`:** Stored strictly as raw UCI thallium stress test defect code (`3` normal, `6` fixed defect, `7` reversible defect — variant-dependent). **Never** mapped to hematologic thalassemia diagnosis.
- **`fasting_blood_sugar_gt_120` / `fbs`:** Stored as boolean threshold indicator (`> 120 mg/dL` vs `<= 120 mg/dL`). **Never** fabricates a specific mg/dL glucose number.
- **`heart_disease_target` / `num`:** Stored as dataset research label (`Research dataset angiographic target code`), **never** promoted to a physician-verified clinical diagnosis.
- **Unrecorded Fields:** Patient real names, LVEF, troponin, medications, nursing notes, and discharge summaries are absent in UCI Heart Disease and remain strictly empty (`No information documented for the selected encounter.`).

## 2. Synthea CSV & FHIR R4 Bundle Adapters (`app/imports/synthea_adapter.py`)
- **`synthea_csv`:** Maps `Id`, `FIRST`, `LAST`, `BIRTHDATE`, `GENDER`, `ADDRESS`, `CITY`, `STATE` into `Patient` (`data_source="SYNTHETIC"`, `external_source_id=Id`) with an initial intake encounter.
- **`fhir_bundle`:** Parses `Bundle.entry[]` for `Patient`, `Encounter` (`IMP` → `IPD`, `AMB` → `OPD`), `Condition`, `Observation` (with UCUM unit & `effectiveDateTime`), and `MedicationRequest`.
- **Idempotency:** Duplicate `external_source_id` + `dataset_name` rows are skipped cleanly and logged in `records_skipped_duplicate`.
