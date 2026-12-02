export interface Patient {
  id: number;
  mrn: string;
  name: string;
  age: number;
  gender: string;
  date_of_birth?: string | null;
  blood_group?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  referring_doctor?: string | null;
  referring_hospital?: string | null;
  insurance_provider?: string | null;
  insurance_policy_number?: string | null;
  created_at: string;
  updated_at: string;
  encounter_count?: number;
  last_visit_date?: string | null;
}

export interface PatientRegisterRequest {
  name: string;
  age: number;
  gender: string;
  date_of_birth?: string | null;
  blood_group?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  referring_doctor?: string | null;
  referring_hospital?: string | null;
  insurance_provider?: string | null;
  insurance_policy_number?: string | null;
  chief_complaint: string;
  encounter_type?: string;
  admitting_doctor?: string;
}

export interface PatientRegisterResponse {
  patient: Patient;
  encounter: Encounter;
}

export interface Encounter {
  id: number;
  patient_id: number;
  admission_date: string;
  discharge_date?: string | null;
  status: string; // active | discharged | summary_draft | summary_approved
  encounter_type: string; // inpatient | outpatient_consultation | follow_up
  primary_diagnosis?: string | null;
  secondary_diagnoses?: string[] | null;
  admitting_doctor?: string | null;
  department: string;
  notes?: string | null;
  created_at: string;
  updated_at: string;
  patient?: Patient;
  document_count?: number;
  medication_count?: number;
  summary_status?: string | null;
  discharge_summary_id?: number | null;
}

export interface DocumentItem {
  id: number;
  encounter_id: number;
  file_name: string;
  file_path: string;
  file_type: string;
  file_size_bytes: number;
  page_count?: number | null;
  document_type?: string | null;
  source_hospital?: string | null;
  source_hospital_name?: string | null;
  source_hospital_city?: string | null;
  source_hospital_type?: string | null;
  hospital_detection_method?: string | null;
  hospital_detection_confidence?: number | null;
  document_date?: string | null;
  is_external: boolean;
  ocr_confidence?: number | null;
  extraction_status: string; // pending | processing | completed | failed | low_quality
  extraction_method?: string | null;
  extracted_char_count?: number;
  extraction_warnings?: string[];
  extraction_error?: string | null;
  created_at: string;
  raw_text?: string | null;
  extracted_data_count?: number;
}

export interface ExtractedData {
  id: number;
  document_id: number;
  data_type: string;
  data: Record<string, any>;
  confidence: number;
  verified_by_doctor: boolean;
  verified_at?: string | null;
  original_text_snippet?: string | null;
  page_number?: number | null;
  extraction_warnings?: string[] | null;
  target_category?: string | null;
  acceptance_status: "pending" | "accepted" | "rejected" | "modified" | string;
  accepted_at?: string | null;
  accepted_by?: string | null;
  rejection_reason?: string | null;
  created_at: string;
}

export interface AcceptExtractionRequest {
  accepted_items: number[];
  rejected_items: number[];
  modified_items: Array<{
    id: number;
    data?: Record<string, any>;
    target_category?: string;
  }>;
}

export interface AcceptExtractionResponse {
  document_id: number;
  accepted_count: number;
  rejected_count: number;
  modified_count: number;
  pending_count: number;
  message: string;
}

export interface SetHospitalRequest {
  hospital_name: string;
  hospital_city?: string | null;
  hospital_type?: string | null;
  is_external?: boolean;
}

export interface CategoryCompletenessSource {
  hospital: string;
  is_external: boolean;
  document_count: number;
}

export interface CategoryCompletenessItem {
  name: string;
  title: string;
  priority: "critical" | "high" | "medium" | "standard" | string;
  format: string;
  status: "found" | "partial" | "missing" | string;
  sources: CategoryCompletenessSource[];
  data_point_count: number;
}

export interface CategoryCompletenessResponse {
  encounter_id: number;
  categories: CategoryCompletenessItem[];
  ready_to_generate: boolean;
}

export interface PatientHospitalItem {
  hospital_name: string;
  hospital_city?: string | null;
  hospital_type: string;
  is_external: boolean;
  document_count: number;
  date_range: {
    earliest?: string | null;
    latest?: string | null;
  };
}

export interface SystemConfig {
  environment: string;
  llm_provider: string;
  storage: string;
  home_hospital_name: string;
  home_hospital_city: string;
}

export interface DocumentDiagnostic {
  document_id: number;
  file_name: string;
  file_type: string;
  file_size_bytes: number;
  page_count: number;
  ocr_confidence: number;
  extraction_status: string;
  extraction_error?: string | null;
  extraction_method?: string | null;
  extracted_char_count: number;
  raw_text_length: number;
  raw_text_preview: string;
  structured_tables_count: number;
  pii_stripped_length: number;
  pii_strip_ratio: number;
  pii_items_stripped: string[];
  document_type_classified?: string | null;
  classification_confidence: number;
  extraction_prompt_used: string;
  extracted_data_count: number;
  extracted_data_types: Record<string, number>;
  extraction_warnings: string[];
  llm_input_text_length: number;
  llm_input_preview: string;
  llm_response_length: number;
  llm_model_used: string;
  processing_time_seconds: number;
}

export interface PipelineDocumentStatus {
  id: number;
  file_name: string;
  extraction_status: string;
  extraction_method?: string | null;
  extracted_char_count: number;
  data_points: number;
  warnings_count: number;
}

export interface PipelineStatus {
  encounter_id: number;
  documents: PipelineDocumentStatus[];
  total_extracted_data_points: number;
  summary_generation_possible: boolean;
  blockers: string[];
}

export interface LabResultItem {
  test_name: string;
  standardized_name: string;
  category: string;
  value?: string | null;
  value_numeric?: number | null;
  unit?: string | null;
  standardized_unit?: string | null;
  reference_range_text?: string | null;
  reference_low?: number | null;
  reference_high?: number | null;
  is_abnormal: boolean;
  abnormality_direction: "high" | "low" | "normal" | string;
  flag_as_printed?: string | null;
  clinical_significance: "critical" | "abnormal" | "normal" | string;
  confidence: number;
  source_document_id?: number | null;
  source_file_name?: string | null;
}

export interface LabSummary {
  encounter_id: number;
  categories: Record<string, LabResultItem[]>;
  trends: Record<string, any>;
  missing_expected_tests: string[];
  extraction_warnings_count: number;
  extraction_warnings: string[];
}

export interface ExaminationFindings {
  id?: number;
  encounter_id: number;
  bp_systolic?: number | null;
  bp_diastolic?: number | null;
  heart_rate?: number | null;
  spo2?: number | null;
  respiratory_rate?: number | null;
  temperature?: number | null;
  weight_kg?: number | null;
  height_cm?: number | null;
  bmi?: number | null;
  heart_sounds?: string | null;
  murmurs?: string | null;
  jvp?: string | null;
  pedal_edema?: string | null;
  breath_sounds?: string | null;
  added_sounds?: string | null;
  pallor: boolean;
  cyanosis: boolean;
  clubbing: boolean;
  lymphadenopathy: boolean;
  additional_findings?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface MedicalHistory {
  patient_mrn: string;
  comorbidities: string[];
  past_procedures: Array<{
    date?: string;
    procedure?: string;
    hospital?: string;
    details?: string;
  }>;
  baseline_medications: Medication[];
  external_documents_count: number;
}

export interface Medication {
  id: number;
  encounter_id: number;
  drug_name: string;
  generic_name?: string | null;
  dose: string;
  frequency: string;
  route: string;
  status: string; // continued | new | modified | stopped
  reason_for_change?: string | null;
  previous_dose?: string | null;
  source_document_id?: number | null;
  verified_by_doctor: boolean;
  created_at: string;
}

export interface FieldChange {
  field: string;
  from?: string | null;
  to?: string | null;
}

export interface MedicationChangeDetail {
  medication_id: number;
  drug_name: string;
  changes: FieldChange[];
}

export interface MedicationDiff {
  added: Medication[];
  removed: Medication[];
  modified: MedicationChangeDetail[];
  unchanged: Medication[];
}

export interface TimelineEvent {
  id: number;
  encounter_id: number;
  event_datetime: string;
  event_type: string;
  title: string;
  description?: string | null;
  severity?: string | null;
  source_document_id?: number | null;
  created_at: string;
}

export interface CriticalAlert {
  id: string;
  category: "lab_critical" | "lab_delta" | "verify_flag" | "guideline_gap" | string;
  label: string;
  value: string;
  severity: "critical" | "warning" | "info" | string;
  trend?: "up" | "down" | "neutral" | "warning" | string | null;
  section_key?: string | null;
}

export interface EvidenceLink {
  id: number;
  section_id: number;
  sentence_index: number;
  source_document_id?: number | null;
  page_number?: number | null;
  source_text: string;
  confidence: number;
}

export interface SummarySection {
  id: number;
  summary_id: number;
  section_key: string;
  section_title: string;
  content: string;
  sort_order: number;
  priority: "critical" | "high" | "medium" | "standard" | string;
  section_format: "text" | "table" | "structured_form" | string;
  is_edited: boolean;
  edited_at?: string | null;
  auto_promoted?: boolean;
  original_content?: string | null;
  flags?: string[] | null;
  evidence_links: EvidenceLink[];
}

export interface DischargeSummary {
  id: number;
  encounter_id: number;
  version: number;
  status: string; // draft | reviewed | approved
  summary_type: string; // discharge | consultation
  approved_by?: string | null;
  approved_at?: string | null;
  llm_model?: string | null;
  llm_provider?: string | null;
  generation_time_seconds?: number | null;
  flags_count: number;
  created_at: string;
  updated_at: string;
  sections: SummarySection[];
  critical_alerts?: CriticalAlert[];
}

export interface VerifyFlagResponse {
  section_key: string;
  remaining_flags: string[];
  priority: string;
  auto_promoted: boolean;
  summary_flags_count: number;
  content: string;
}

export interface AuditLog {
  id: number;
  created_at: string;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: number;
  description?: string | null;
  before_state?: Record<string, unknown> | null;
  after_state?: Record<string, unknown> | null;
  ip_address?: string | null;
  extra_metadata?: Record<string, unknown> | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

// ============================================================================
// Clinical Document Intelligence & Factuality Verification Types (v3.1)
// ============================================================================

export interface ClinicalOption {
  code: string;
  label: string;
}

export interface MasterCategoryMeta {
  code: string;
  key: string;
  title: string;
  primary_reviewer: string;
  additional_reviewer: string;
  critical: boolean;
}

export interface ClinicalMetadataResponse {
  professional_roles: ClinicalOption[];
  medical_specialties: ClinicalOption[];
  master_categories: MasterCategoryMeta[];
  processing_statuses: string[];
  error_origins: string[];
}

export interface ProcessingJobItem {
  id: number;
  job_uid: string;
  document_id: number;
  stage: string;
  status: string;
  retry_count: number;
  error_details?: string | null;
  metrics_json?: Record<string, unknown> | null;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface ClinicalDocumentItem {
  id: number;
  encounter_id: number;
  file_name: string;
  file_path: string;
  file_type: string;
  file_size_bytes: number;
  page_count?: number | null;
  document_type?: string | null;
  checksum_sha256?: string | null;
  clinical_department?: string | null;
  author_name?: string | null;
  professional_role?: string | null;
  document_date?: string | null;
  clinical_event_date?: string | null;
  uploading_user?: string | null;
  processing_status: string;
  review_status: string;
  extraction_status: string;
  extraction_error?: string | null;
  quarantine_reason?: string | null;
  has_handwriting: boolean;
  has_tables: boolean;
  has_charts: boolean;
  security_flags?: string[] | null;
  source_hospital_name?: string | null;
  is_external: boolean;
  is_duplicate_upload: boolean;
  facts_count: number;
  created_at: string;
  jobs: ProcessingJobItem[];
}

export interface DocumentPageItem {
  id: number;
  document_id: number;
  page_number: number;
  page_category: string;
  clinical_department?: string | null;
  professional_role?: string | null;
  document_date?: string | null;
  original_image_path?: string | null;
  processed_image_path?: string | null;
  native_text?: string | null;
  ocr_text?: string | null;
  ocr_confidence?: number | null;
  has_text: boolean;
  has_tables: boolean;
  has_handwriting: boolean;
  has_images: boolean;
  has_charts: boolean;
  tables_json?: Array<{ headers: string[]; rows: string[][] }> | null;
  charts_json?: Array<Record<string, unknown>> | null;
  extraction_status: string;
}

export interface EvidenceSpanItem {
  id: number;
  evidence_uid: string;
  document_id: number;
  page_id?: number | null;
  page_number: number;
  original_text: string;
  char_start?: number | null;
  char_end?: number | null;
  bounding_box?: Record<string, unknown> | null;
  table_row?: number | null;
  table_col?: number | null;
  evidence_type: string;
  clinical_event_date?: string | null;
}

export interface ClinicalFactItem {
  id: number;
  fact_uid: string;
  patient_id: number;
  encounter_id: number;
  document_id: number;
  evidence_span_id?: number | null;
  master_category: string;
  master_category_title?: string | null;
  fact_type: string;
  fact_label: string;
  original_text: string;
  original_value?: string | null;
  original_unit?: string | null;
  normalized_value?: string | null;
  normalized_unit?: string | null;
  normalized_term?: string | null;
  conversion_method?: string | null;
  structured_payload?: Record<string, unknown> | null;
  extraction_status: string;
  clinical_event_status: string;
  negation_status: string;
  uncertainty_status: string;
  verification_status: string;
  human_review_status: string;
  clinical_event_date?: string | null;
  documentation_date?: string | null;
  source_author?: string | null;
  professional_role?: string | null;
  department?: string | null;
  extraction_confidence: number;
  extraction_version: string;
  parser_version: string;
  duplicate_group_id?: string | null;
  is_duplicate_mention: boolean;
  conflict_group_id?: string | null;
  is_conflicting: boolean;
  conflict_details?: Record<string, unknown> | null;
  assigned_reviewer_role?: string | null;
  assigned_reviewer_name?: string | null;
  error_origins?: string[] | null;
  reviewed_value?: string | null;
  reviewed_category?: string | null;
  evidence_span?: EvidenceSpanItem | null;
  document_name?: string | null;
  created_at: string;
}

export interface CategorySummaryTile {
  code: string;
  key: string;
  title: string;
  primary_reviewer: string;
  additional_reviewer: string;
  critical: boolean;
  document_count: number;
  fact_count: number;
  uncertain_count: number;
  conflicting_count: number;
  pending_review_count: number;
  reviewed_count: number;
  re_review_required_count: number;
  missing_information: boolean;
  latest_summary?: string | null;
}

export interface DailyRecordGroup {
  day_date: string;
  day_number: number;
  entries: ClinicalFactItem[];
  roles_represented: string[];
  departments_represented: string[];
  conflicts_count: number;
  uncertain_count: number;
}

export interface PhysicianReviewCreate {
  encounter_id: number;
  target_type: "fact" | "claim" | "document" | "category" | "daily" | "summary";
  target_id: number;
  reviewer_id?: string;
  reviewer_name?: string;
  reviewer_role?: string;
  decision: "ACCEPT" | "CORRECT" | "REJECT" | "MARK_UNCERTAIN" | "NOT_APPLICABLE" | "REQUEST_CLARIFICATION" | "ASSIGN_SPECIALIST" | "ESCALATE";
  reviewed_value?: Record<string, unknown>;
  correction_reason?: string;
  assigned_to_role?: string;
}

export interface PhysicianReviewItem {
  id: number;
  review_uid: string;
  patient_id: number;
  encounter_id: number;
  target_type: string;
  target_id: number;
  reviewer_id: string;
  reviewer_name: string;
  reviewer_role: string;
  original_value?: Record<string, unknown> | null;
  reviewed_value?: Record<string, unknown> | null;
  decision: string;
  correction_reason?: string | null;
  assigned_to_role?: string | null;
  review_version: number;
  created_at: string;
}

export interface ClinicalReportSummaryItem {
  id: number;
  patient_id: number;
  encounter_id?: number | null;
  document_id?: number | null;
  summary_scope: string;
  scope_key: string;
  summary_text: string;
  source_fact_ids: number[];
  evidence_refs: Array<{ fact_id: number; document_id: number; page_number: number; quote: string }>;
  includes_unreviewed: boolean;
  unresolved_contradictions_count: number;
  model_version: string;
  prompt_version: string;
  summary_version: number;
  verification_status: string;
  review_status: string;
  created_at: string;
}

export interface ExportReportResponse {
  report_type: string;
  report_version: number;
  generated_at: string;
  patient_mrn: string;
  patient_name: string;
  encounter_id: number;
  review_status: string;
  is_draft: boolean;
  draft_warning?: string | null;
  unresolved_issues: string[];
  source_documents: Array<{ id: number; file_name: string; checksum?: string | null; role?: string | null }>;
  reviewer_details: Array<{ reviewer_name: string; reviewer_role: string; decision: string; timestamp: string }>;
  content_markdown: string;
}

export interface ClaimEvidenceItem {
  id: number;
  evidence_id: string;
  claim_id: number;
  document_id?: number | null;
  document_title?: string | null;
  page_number?: number | null;
  source_text: string;
  match_type: string;
  retrieval_score: number;
  evidence_rank: number;
  is_contradictory: boolean;
  created_at: string;
}

export interface SummaryClaimItem {
  id: number;
  claim_id: string;
  summary_id: number;
  encounter_id: number;
  patient_id: number;
  section_name: string;
  claim_text: string;
  claim_type: string;
  source_status: string;
  verification_status: string;
  error_type?: string | null;
  confidence: number;
  criticality: string;
  verifier_version?: string | null;
  verified_at?: string | null;
  doctor_reviewed: boolean;
  doctor_review_status?: string | null;
  doctor_notes?: string | null;
  reasoning?: string | null;
  temporal_analysis?: Record<string, unknown> | null;
  evidences: ClaimEvidenceItem[];
  created_at: string;
}

export interface CriticalOmissionItem {
  fact_key: string;
  label: string;
  master_category: string;
  status: string;
  message: string;
}

export interface SummaryVerificationOverview {
  summary_id: number;
  total_claims: number;
  supported_claims: number;
  partially_supported_claims: number;
  unsupported_claims: number;
  contradicted_claims: number;
  temporally_inconsistent_claims: number;
  unverifiable_claims: number;
  critical_errors_count: number;
  overall_factuality_score: number;
  evidence_coverage_rate: number;
  verifier_version: string;
  verified_at?: string | null;
  claims_by_section: Record<string, SummaryClaimItem[]>;
  claims_by_error_type: Record<string, number>;
  omissions?: CriticalOmissionItem[];
}

export interface VerificationExperimentItem {
  id: number;
  experiment_id: string;
  name: string;
  description?: string | null;
  dataset_version: string;
  dataset_split: string;
  generator_model: string;
  generator_version: string;
  verifier_model: string;
  verifier_version: string;
  baseline_model?: string | null;
  baseline_version?: string | null;
  prompt_version: string;
  status: string;
  started_at?: string | null;
  completed_at?: string | null;
  summary_metrics_json?: {
    proposed?: Record<string, unknown>;
    baseline?: Record<string, unknown>;
    delta_f1?: number;
    delta_accuracy?: number;
  };
  total_claims_evaluated?: number;
  created_at: string;
}

// ============================================================================
// HIS Physician Auth, Dashboard, IPD/OPD & Patient 360° Types (v3.2)
// ============================================================================

export interface DemoClinicianAccount {
  id: number;
  username: string;
  display_name: string;
  professional_role: string;
  specialty: string;
  department: string;
  is_researcher: boolean;
  is_admin: boolean;
}

export interface ClinicianProfile {
  id: number;
  professional_uid: string;
  username: string;
  display_name: string;
  email?: string | null;
  organization_id: number;
  organization_name: string;
  department_id?: number | null;
  department_name?: string | null;
  professional_role: string;
  specialty: string;
  access_all_org_patients: boolean;
  is_researcher: boolean;
  is_admin: boolean;
  review_responsibilities: string[];
  assigned_patients_count: number;
  assigned_encounters_count: number;
}

export interface PhysicianDashboardData {
  clinician: ClinicianProfile;
  my_assigned_patients_count: number;
  active_ipd_admissions_count: number;
  todays_opd_consultations_count: number;
  scheduled_followups_count: number;
  pending_reviews_count: number;
  unresolved_discrepancies_count: number;
  recent_documents: Array<{
    id: number;
    file_name: string;
    encounter_id: number;
    patient_mrn: string;
    processing_status: string;
    created_at: string;
  }>;
  recent_activity: Array<{
    id: number;
    actor: string;
    action: string;
    entity_type: string;
    description?: string | null;
    created_at: string;
  }>;
}

export interface DirectoryPatientItem {
  id: number;
  mrn: string;
  name: string;
  age: number;
  gender: string;
  data_source: string;
  external_source_id?: string | null;
  latest_encounter_id?: number | null;
  encounter_type?: "IPD" | "OPD" | string | null;
  clinical_reason?: string | null;
  assigned_physician?: string | null;
  department?: string | null;
  last_updated: string;
  encounter_status?: string | null;
  review_status: string;
  document_count: number;
  ward_bed?: string | null;
  follow_up_date?: string | null;
}

export interface DuplicateCandidate {
  id: number;
  mrn: string;
  name: string;
  age: number;
  gender: string;
  phone?: string | null;
  date_of_birth?: string | null;
  match_reason: string;
}

export interface WorkspaceRegisterPayload {
  existing_patient_mrn?: string;
  confirm_not_duplicate?: boolean;
  mrn?: string;
  name: string;
  age?: number;
  date_of_birth?: string | null;
  gender: string;
  blood_group?: string | null;
  preferred_language?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  emergency_contact_relationship?: string | null;
  registration_source?: string;
  assigned_physician_id?: number;
  department?: string;
  data_source?: string;
  known_allergies?: string[];
  past_medical_history?: string;
  past_surgical_history?: string;
  existing_medications?: Array<{ drug_name: string; dose: string; frequency: string; route: string }>;
  risk_factors?: string[];
  create_initial_encounter?: boolean;
  encounter_mode?: "OPD" | "IPD";
  reason_for_visit?: string;
  chief_complaint?: string;
  visit_type?: string;
  referral_source?: string;
  follow_up_date?: string | null;
  admission_type?: string;
  ward?: string;
  room?: string;
  bed?: string;
  initial_assessment?: string;
}

export interface Patient360Encounter {
  id: number;
  patient_id: number;
  admission_date: string;
  discharge_date?: string | null;
  status: string;
  clinical_status_code: string;
  encounter_type: string;
  encounter_mode: "IPD" | "OPD";
  referring_encounter_id?: number | null;
  primary_diagnosis?: string | null;
  reason_for_visit?: string | null;
  chief_complaint?: string | null;
  admitting_doctor?: string | null;
  department: string;
  data_source: string;
  discharge_summary_id?: number | null;
  inpatient_details?: {
    admission_uid: string;
    admission_type: string;
    ward?: string | null;
    room?: string | null;
    bed?: string | null;
    admission_status: string;
    discharge_condition?: string | null;
    follow_up_date?: string | null;
  } | null;
  outpatient_details?: {
    consultation_uid: string;
    visit_type: string;
    visit_status: string;
    follow_up_date?: string | null;
    clinical_assessment?: string | null;
    treatment_advice?: string | null;
  } | null;
  created_at: string;
  updated_at: string;
}

export interface CareTeamMember {
  id: number;
  assignment_uid: string;
  encounter_id: number;
  patient_id: number;
  professional_id: number;
  clinician_name: string;
  professional_role: string;
  specialty: string;
  role_in_encounter: string;
  access_scope: string;
  review_responsibility?: string | null;
  assigned_at: string;
  status: string;
}

export interface Patient360Overview {
  patient: Patient & {
    preferred_language?: string | null;
    emergency_contact_relationship?: string | null;
    known_allergies?: string[];
    past_medical_history_summary?: string | null;
    past_surgical_history_summary?: string | null;
    risk_factors_summary?: string[];
    data_source: string;
    external_source_id?: string | null;
    external_dataset_name?: string | null;
  };
  current_encounter?: Patient360Encounter | null;
  encounters: Patient360Encounter[];
  latest_measurements: Array<{
    metric: string;
    value?: string | null;
    unit?: string | null;
    date?: string | null;
    encounter_id: number;
    is_current_encounter: boolean;
    document_id: number;
    review_status: string;
  }>;
  populated_master_categories: string[];
  pending_reviews_count: number;
  clinical_notes_count: number;
  care_team: CareTeamMember[];
}

export interface Patient360CategoryItem {
  id: string;
  order: number;
  group: string;
  label: string;
  master_codes: string[];
  has_data: boolean;
  document_count: number;
  fact_count: number;
  pending_review_count: number;
  conflicting_count: number;
  summary_text: string;
  detailed_records: Array<Record<string, unknown>>;
}

export interface PatientSearchHit {
  kind: string;
  is_ai_summary: boolean;
  category: string;
  snippet: string;
  date?: string | null;
  encounter_id?: number | null;
  document_id?: number | null;
  review_status: string;
}

export interface ClinicalNoteItem {
  id: number;
  note_uid: string;
  patient_id: number;
  encounter_id: number;
  author_name: string;
  professional_role: string;
  department?: string | null;
  template_type: string;
  master_category: string;
  title: string;
  content: string;
  structured_sections?: Record<string, unknown> | null;
  event_datetime: string;
  note_status: string;
  version: number;
  parent_note_id?: number | null;
  amendment_reason?: string | null;
  created_at: string;
}

export interface LongitudinalRecordResponse {
  patient_mrn: string;
  mode: string;
  events: Array<{
    date: string;
    type: string;
    encounter_id: number;
    title: string;
    detail?: string | null;
  }>;
  trends: Record<
    string,
    {
      metric: string;
      unit: string;
      comparable: boolean;
      non_comparable_reason?: string | null;
      points: Array<{
        date: string;
        value: number;
        diastolic?: number;
        unit: string;
        encounter_id: number;
      }>;
    }
  >;
}

