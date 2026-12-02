# Dataset Import Field Mapping & Codebook Safety

## 1. UCI Heart Disease CSV (`app/imports/uci_heart_adapter.py`)
Accepts the long 15-column form (`patient_id`, `age`, `sex`, `chest_pain_type`, `resting_bp_mmhg`, `cholesterol_mg_dl`, `fasting_blood_sugar_gt_120`, `resting_ecg`, `max_heart_rate`, `exercise_angina`, `st_depression`, `st_slope`, `major_vessels`, `thalassemia`, `heart_disease_target`) and the standard Cleveland short headers (`cp`, `trestbps`, `chol`, `fbs`, `restecg`, `thalach`, `exang`, `oldpeak`, `slope`, `ca`, `thal`, `num`).

**Synthetic ID rule.** Raw Cleveland files have no patient id. When `patient_id` is absent the adapter assigns a deterministic id `UCI-{checksum[:8]}-{row_index:04d}` (checksum = SHA-256 of the file text). Re-importing the same file produces the same ids, so duplicates are skipped. This id is an import artefact, not a real identifier.

### Safety rules
- `thal`/`thalassemia` is stored as the raw source code (e.g. `code=6`); never as a hematologic thalassemia diagnosis.
- `fbs` is a `> 120 mg/dL` indicator; no glucose number is fabricated.
- `num`/`target` is a research label; never a verified clinical diagnosis. The Diagnosis category stays empty.
- Names, dates, LVEF, medications, nursing notes and discharge summaries are not invented.

## 2. Synthea CSV and FHIR R4 (`app/imports/synthea_adapter.py`)
- `synthea_csv`: maps `Id`, `FIRST`, `LAST`, `BIRTHDATE`, `GENDER`, `ADDRESS` to `Patient` (`SYNTHETIC`, `external_source_id = Id`) with an intake encounter.
- `fhir_bundle`: reads `Patient`, `Encounter` (`IMP`→IPD, `AMB`→OPD), `Condition`, `Observation` (UCUM unit, `effectiveDateTime`), `MedicationRequest`.

## 3. Idempotency
Same `external_source_id` + `dataset_name` is skipped and counted in `records_skipped_duplicate`. Dry-run (`POST /imports/validate`) never writes patients.
