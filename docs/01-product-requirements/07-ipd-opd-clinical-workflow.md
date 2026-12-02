# IPD & OPD Clinical Workflow

> Source of truth: `backend/app/clinical_workspace/constants.py` (`OPD_TRANSITIONS`, `IPD_TRANSITIONS`) and `service.py`.

## 1. Patient vs Encounter
- **`Patient`**: permanent identity (MRN, demographics, allergies, provenance). Never duplicated on a returning visit.
- **`Encounter`**: one clinical episode, either `OPD` (outpatient consultation) or `IPD` (inpatient admission), linked by `patient_id`.
- `encounter_mode` is derived: `IPD` when `encounter_type == "inpatient"`, else `OPD`.

## 2. OPD Lifecycle
Statuses: `REGISTERED`, `WAITING`, `IN_CONSULTATION`, `INVESTIGATIONS_PENDING`, `REVIEW_PENDING`, `COMPLETED`, `CANCELLED`, plus terminal `CONVERTED_TO_IPD`.

| From | Allowed next |
|---|---|
| `REGISTERED` | `WAITING`, `IN_CONSULTATION`, `CANCELLED` (also direct `COMPLETED` via `POST /encounters/{id}/complete`, or `CONVERTED_TO_IPD` via `POST /encounters/{id}/admit`) |
| `WAITING` | `IN_CONSULTATION`, `CANCELLED` |
| `IN_CONSULTATION` | `INVESTIGATIONS_PENDING`, `REVIEW_PENDING`, `COMPLETED`, `CANCELLED` |
| `INVESTIGATIONS_PENDING` | `IN_CONSULTATION`, `REVIEW_PENDING`, `COMPLETED`, `CANCELLED` |
| `REVIEW_PENDING` | `COMPLETED`, `IN_CONSULTATION` |
| `COMPLETED` | `REVIEW_PENDING` |
| `CANCELLED`, `CONVERTED_TO_IPD` | terminal |

A converted OPD is read-only: completing it returns `409 Conflict`.

## 3. IPD Lifecycle
Statuses: `ADMISSION_PENDING`, `ADMITTED`, `UNDER_OBSERVATION`, `TRANSFERRED`, `DISCHARGE_PLANNED`, `DISCHARGED`, `CANCELLED`.

| From | Allowed next |
|---|---|
| `ADMISSION_PENDING` | `ADMITTED`, `CANCELLED` |
| `ADMITTED` | `UNDER_OBSERVATION`, `TRANSFERRED`, `DISCHARGE_PLANNED`, `DISCHARGED`, `CANCELLED` |
| `UNDER_OBSERVATION` | `ADMITTED`, `TRANSFERRED`, `DISCHARGE_PLANNED`, `DISCHARGED` |
| `TRANSFERRED` | `ADMITTED`, `UNDER_OBSERVATION`, `DISCHARGE_PLANNED`, `DISCHARGED` |
| `DISCHARGE_PLANNED` | `DISCHARGED`, `ADMITTED` |
| `DISCHARGED`, `CANCELLED` | terminal |

Repeat discharge, or discharging a non-inpatient encounter, is rejected (`409` / `400`). Discharge preserves all notes, documents and extracted facts.

## 4. OPD → IPD Conversion (`POST /encounters/{id}/admit` → `201 Created`)
1. Source OPD is marked `CONVERTED_TO_IPD` (never deleted or mutated otherwise).
2. A new IPD encounter is created with `referring_encounter_id = <opd id>`.
3. Active care-team assignments are copied to the IPD encounter.
4. Re-converting a terminal OPD (`CONVERTED_TO_IPD`, `COMPLETED`, `CANCELLED`) returns `409 Conflict`.

## 5. Atomic Registration
`POST /workspace/patients/register` creates patient + encounter + medications in a single transaction. A failure after encounter creation rolls back the patient too. A potential duplicate returns `409 POTENTIAL_DUPLICATE_PATIENT` unless `confirm_not_duplicate=true`.

Regression coverage: `backend/tests/test_his_state_machine_regressions.py`.
