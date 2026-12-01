# HIS, Clinical Intelligence & Patient 360° REST API Specification (`/api/v1`)

## 1. Clinician Auth & Dashboard
- `GET /auth/demo-accounts` — List seeded clinician accounts for quick workspace switching.
- `POST /auth/login` — Issue `PhysicianSession` bearer token (`username`, `demo_pin`).
- `GET /physicians/me` — Resolved clinician profile, specialty, department, and assigned counts.
- `GET /physicians/me/dashboard` — Live counters (My Patients, Active IPD, Today's OPD, Follow-Ups, Pending Reviews, Unresolved Discrepancies) + recent activity.
- `GET /physicians/me/patients` — Paginated authorized patient directory (`search`, `scope`, `department`, `data_source`, `has_documents`).

## 2. Duplicate-Guarded Registration & Encounter Lifecycle
- `GET /workspace/patients/check-duplicates` — Match existing patients by `mrn`, `phone`, `name`, `date_of_birth`.
- `POST /workspace/patients/register` — Register new permanent `Patient` (returns `409 POTENTIAL_DUPLICATE_PATIENT` unless `confirm_not_duplicate=true`) OR attach new encounter via `existing_patient_mrn`.
- `POST /workspace/patients/{patient_ref}/encounters` — Open new `OPD` or `IPD` encounter on existing patient.
- `POST /encounters/{encounter_id}/admit` — Convert `OPD` encounter (`CONVERTED_TO_IPD`) into a linked `IPD` admission (`referring_encounter_id`).
- `POST /encounters/{encounter_id}/discharge` — Discharge `IPD` encounter preserving clinical history.
- `POST /encounters/{encounter_id}/complete` — Complete `OPD` consultation with documented assessment/follow-up.
- `GET|POST /encounters/{encounter_id}/assignments` — List or grant multidisciplinary `CareTeamAssignment` access.

## 3. Manual Clinical Notes & Versioned Amendments
- `GET /workspace/note-templates` — 11 structured clinical note templates + 31 category definitions.
- `GET|POST /encounters/{encounter_id}/notes` — List or author encounter clinical notes (`DRAFT` / `FINALIZED`).
- `POST /notes/{note_id}/amend` — Create versioned addendum (`version + 1`, `parent_note_id`) while marking original `AMENDED`.

## 4. Patient 360° Workspace & Dataset Provenance
- `GET /workspace/patients/{patient_ref}/overview` — Persistent header, encounters, latest dated measurements with encounter provenance, care team.
- `GET /workspace/patients/{patient_ref}/categories` — All 31 grouped clinical categories with `summary_text` and `detailed_records`.
- `GET /workspace/patients/{patient_ref}/search?q=...` — Scoped in-patient search labeling AI summaries `[AI-GENERATED SUMMARY]`.
- `GET /workspace/patients/{patient_ref}/longitudinal` — 6-mode chronological timeline + unit-checked numeric trend series.
- `GET /imports/catalog`, `GET /imports`, `POST /imports/validate` (dry-run), `POST /imports` — Provenance-tracked dataset ingestion (`uci_heart_csv`, `synthea_csv`, `fhir_bundle`).
