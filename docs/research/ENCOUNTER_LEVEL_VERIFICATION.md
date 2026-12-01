# Encounter-Level & Longitudinal Factuality Verification

## 1. Encounter-Scoped vs Longitudinal Grounding
- Every `SummaryClaim` stores both `encounter_id` and `patient_id`.
- `retrieve_evidence_for_claim(db, encounter_id, claim_text, patient_id)` retrieves Layer-1 `Document` / `DocumentPage` / `EvidenceSpan` passages strictly belonging to that patient, prioritizing current-encounter documents while flagging cross-encounter temporal shifts.

## 2. Temporal & Cross-Encounter Safeguards
1. **Historical vs Current Measurement Separation:** `Patient360Overview.latest_measurements` explicitly tags `is_current_encounter: bool` and `encounter_id` alongside exact `date` and `unit` so prior encounter LVEF or creatinine values are never silently presented as current admission values.
2. **Temporal Consistency Verifier:** `verify_claim_hybrid` evaluates claim dates and clinical temporal qualifiers (`admission` vs `discharge`, prior PCI year vs current stay) and flags `TEMPORALLY_INCONSISTENT` (`WRONG_DATE_OR_TIMELINE`) when dates conflict with source evidence.
3. **Blind Benchmark Execution:** During `POST /api/v1/experiments`, both `PROPOSED_HYBRID` and `BASELINE_LLM_JUDGE` verifiers run strictly blind to `GoldStandardAnnotation.perturbation_type` and `SYNTHETIC` demo data can be excluded via `exclude_synthetic: true`.
