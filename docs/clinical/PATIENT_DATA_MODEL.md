# HIS & Patient 360° Data Model (`v3.2`)

## 1. Core Entity Relationships
- **`organizations`** (`id`, `org_code`, `name`, `city`, `status`)
  - 1-to-many → **`departments`** (`id`, `organization_id`, `code`, `name`, `specialty`)
  - 1-to-many → **`healthcare_professionals`** (`id`, `professional_uid`, `username`, `display_name`, `organization_id`, `department_id`, `professional_role`, `specialty`, `access_all_org_patients`, `is_researcher`, `is_admin`)
  - 1-to-many → **`patients`** (`id`, `mrn`, `organization_id`, `primary_physician_id`, `data_source`, `external_source_id`, `external_dataset_name`, `known_allergies`, `past_medical_history_summary`, `past_surgical_history_summary`, `risk_factors_summary`)
- **`physician_sessions`** (`session_token`, `professional_id`, `expires_at`, `is_revoked`)
- **`encounters`** (`id`, `patient_id`, `organization_id`, `encounter_mode` [`OPD`|`IPD`], `clinical_status_code`, `referring_encounter_id`, `reason_for_visit`, `chief_complaint`, `data_source`)
  - 1-to-1 optional → **`inpatient_admissions`** (`ward`, `room`, `bed`, `admission_type`, `admission_status`, `discharge_condition`, `discharge_advice`, `follow_up_date`)
  - 1-to-1 optional → **`outpatient_consultations`** (`visit_type`, `referral_source`, `visit_status`, `clinical_assessment`, `treatment_advice`, `follow_up_date`)
  - 1-to-many → **`care_team_assignments`** (`encounter_id`, `patient_id`, `professional_id`, `role_in_encounter`, `access_scope`, `status`)
  - 1-to-many → **`clinical_note_entries`** (`note_uid`, `encounter_id`, `patient_id`, `template_type`, `master_category`, `title`, `content`, `note_status` [`DRAFT`|`FINALIZED`|`AMENDED`], `version`, `parent_note_id`, `amendment_reason`)
- **`dataset_import_records`** (`import_uid`, `dataset_name`, `adapter_type`, `data_category`, `source_checksum`, `is_dry_run`, `records_total`, `records_imported`, `records_skipped_duplicate`, `validation_errors`, `id_mappings`)

## 2. Immutability Invariants
1. **Layer 1 Raw Documents & Evidence Spans:** Immutable after ingestion.
2. **Layer 2 Extracted `ClinicalFact`:** Original extracted values never overwritten; physician corrections create versioned `PhysicianReview` rows (`Layer 3`).
3. **Manual `ClinicalNoteEntry`:** Once `FINALIZED`, edits are prohibited; `POST /api/v1/notes/{id}/amend` marks the prior version `AMENDED` and inserts a linked `version + 1` row with `parent_note_id` and mandatory `amendment_reason`.
